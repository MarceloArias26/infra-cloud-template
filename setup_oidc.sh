#!/usr/bin/env bash
# Configura el CI/CD con OIDC: GitHub Actions -> Google Cloud, sin claves.
# Se puede correr varias veces: si algo ya existe, lo saltea.
export PATH="$PATH:$HOME/google-cloud-sdk/bin"
PROJECT_ID="unlu-ia-arias"
REGION="us-central1"
REPO="MarceloArias26/infra-cloud-template"
POOL_ID="github-pool"
SA_NAME="ci-artifact-writer"
SA="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

echo "1/5 Habilitando APIs..."
gcloud services enable iam.googleapis.com iamcredentials.googleapis.com \
  sts.googleapis.com artifactregistry.googleapis.com --project="$PROJECT_ID" || exit 1

echo "2/5 Creando el pool y el provider de GitHub..."
gcloud iam workload-identity-pools create "$POOL_ID" --project="$PROJECT_ID" \
  --location=global --display-name="GitHub Actions" 2>&1 | tail -1
gcloud iam workload-identity-pools providers create-oidc github-provider --project="$PROJECT_ID" \
  --location=global --workload-identity-pool="$POOL_ID" \
  --issuer-uri="https://token.actions.githubusercontent.com" \
  --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" \
  --attribute-condition="assertion.repository=='${REPO}'" 2>&1 | tail -1

echo "3/5 Creando la cuenta de servicio..."
gcloud iam service-accounts create "$SA_NAME" --project="$PROJECT_ID" 2>&1 | tail -1
gcloud artifacts repositories add-iam-policy-binding infra-cloud-template \
  --project="$PROJECT_ID" --location="$REGION" \
  --member="serviceAccount:${SA}" --role=roles/artifactregistry.writer >/dev/null || exit 1

echo "4/5 Dando permiso a tu repo para usar esa cuenta..."
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')
gcloud iam service-accounts add-iam-policy-binding "$SA" --project="$PROJECT_ID" \
  --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL_ID}/attribute.repository/${REPO}" >/dev/null || exit 1
WIP=$(gcloud iam workload-identity-pools providers describe github-provider --project="$PROJECT_ID" \
  --location=global --workload-identity-pool="$POOL_ID" --format='value(name)')

echo "5/5 Cargando las variables en GitHub..."
ok=1
gh variable set GCP_PROJECT_ID --repo "$REPO" --body "$PROJECT_ID" || ok=0
gh variable set GCP_WORKLOAD_IDENTITY_PROVIDER --repo "$REPO" --body "$WIP" || ok=0
gh variable set GCP_SERVICE_ACCOUNT --repo "$REPO" --body "$SA" || ok=0

echo
if [ "$ok" = "1" ]; then
  echo "LISTO: las 3 variables quedaron cargadas en GitHub."
else
  echo "Google Cloud quedo configurado, pero GitHub no me dejo cargar las variables."
  echo "Cargalas a mano en GitHub (Settings > Secrets and variables > Actions > Variables):"
  echo "  GCP_PROJECT_ID = $PROJECT_ID"
  echo "  GCP_WORKLOAD_IDENTITY_PROVIDER = $WIP"
  echo "  GCP_SERVICE_ACCOUNT = $SA"
fi
