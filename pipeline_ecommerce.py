import sys
import pandas as pd
import numpy as np
import hashlib
import io
import unicodedata


# Lecture du dataset

input_bytes = sys.stdin.buffer.read()

df = None
for enc in ['utf-8-sig', 'utf-8', 'latin1', 'cp1252']:
    try:
        df = pd.read_csv(io.BytesIO(input_bytes), encoding=enc)
        print(f"Encodage detecte: {enc}", file=sys.stderr)
        break
    except Exception:
        continue

data = df.copy()

print(f"{len(data)} lignes | {len(data.columns)} colonnes", file=sys.stderr)


# Fonction de normalisation des noms de colonnes

def normalize(text):
    text = unicodedata.normalize('NFKD', str(text))
    text = text.encode('ascii', 'ignore').decode('utf-8')
    return text.lower().strip().replace(' ', '').replace('_', '')

def norm_col(col):
    return normalize(col)


# Anonymisation RGPD (pseudonymisation par hash SHA-256)

def safe_hash(val):
    if pd.isna(val):
        return np.nan
    return hashlib.sha256(str(val).encode()).hexdigest()[:16]

for col in data.columns:
    norm = norm_col(col)
    if any(x in norm for x in ['email', 'telephone', 'phone', 'carte', 'credit', 'numero']):
        data[col] = data[col].apply(safe_hash)
        print(f"Pseudonymise: {col}", file=sys.stderr)


# Agregation de l'age en tranches

age_col = next((c for c in data.columns if 'age' in norm_col(c)), None)

if age_col:
    def tranche(a):
        try:
            a = float(a)
            if a < 18: return "0-17"
            elif a <= 30: return "18-30"
            elif a <= 40: return "31-40"
            elif a <= 50: return "41-50"
            elif a <= 60: return "51-60"
            else: return "61+"
        except:
            return "Inconnu"

    data["TrancheAge"] = data[age_col].apply(tranche)
    data.drop(columns=[age_col], inplace=True)
    print(f"TrancheAge creee depuis '{age_col}'", file=sys.stderr)


# Suppression des colonnes trop sensibles

cols_to_remove = []

for col in data.columns:
    norm = norm_col(col)
    if any(x in norm for x in ['nom', 'prenom', 'adresse', 'naissance', 'ville', 'codepostal']):
        cols_to_remove.append(col)

if cols_to_remove:
    data.drop(columns=cols_to_remove, inplace=True)
    print(f"Colonnes supprimees: {cols_to_remove}", file=sys.stderr)


# Nettoyage des donnees (dates, valeurs manquantes)

for col in data.columns:
    if 'date' in norm_col(col):
        data[col] = pd.to_datetime(data[col], errors='coerce', format='mixed')
        data[col] = data[col].dt.strftime('%Y-%m-%d')

for col in data.columns:
    if data[col].dtype in [np.float64, np.int64]:
        data[col] = data[col].fillna(data[col].median())
    else:
        data[col] = data[col].fillna("Inconnu")


# Suppression des doublons

before = len(data)
data.drop_duplicates(inplace=True)
print(f"{before - len(data)} doublons supprimes", file=sys.stderr)


# Detection et suppression des anomalies par methode IQR

montant_col = next((c for c in data.columns if 'montanttotalachats' in norm_col(c)), None)

if montant_col:
    data[montant_col] = pd.to_numeric(data[montant_col], errors='coerce')
    data = data.dropna(subset=[montant_col])

    Q1 = data[montant_col].quantile(0.25)
    Q3 = data[montant_col].quantile(0.75)
    IQR = Q3 - Q1

    mask_anomalie = (
        (data[montant_col] < Q1 - 1.5 * IQR) |
        (data[montant_col] > Q3 + 1.5 * IQR)
    )

    nb = mask_anomalie.sum()
    data = data[~mask_anomalie]

    print(f"{nb} anomalies supprimees (IQR sur '{montant_col}')", file=sys.stderr)


# Creation des colonnes derivees

client_col = next((c for c in data.columns if 'clientid' in norm_col(c)), None)
freq_col = next((c for c in data.columns if 'freq' in norm_col(c)), None)

print(f"client_col={client_col} | montant_col={montant_col} | freq_col={freq_col}", file=sys.stderr)

if client_col and montant_col:
    data["MontantTotalDepenseClient"] = data.groupby(client_col)[montant_col].transform('sum')
    print("MontantTotalDepenseClient creee", file=sys.stderr)

if freq_col:
    data["ClientActifPlus5Achats"] = pd.to_numeric(
        data[freq_col], errors='coerce'
    ).fillna(0) > 5
    nb_actifs = data["ClientActifPlus5Achats"].sum()
    print(f"ClientActifPlus5Achats creee depuis '{freq_col}' ({nb_actifs} clients actifs)", file=sys.stderr)
else:
    data["ClientActifPlus5Achats"] = False
    print("freq_col non trouvee - ClientActifPlus5Achats initialisee a False", file=sys.stderr)


# Export final en CSV

print(f"FINAL: {len(data)} lignes | {len(data.columns)} colonnes | PowerBI Ready", file=sys.stderr)

output = data.to_csv(index=False, encoding='utf-8', lineterminator="\n")
sys.stdout.buffer.write(output.encode('utf-8'))