AKS_NAME=$(az aks list --query "[0].name" -o tsv)

AKS_RG=$(az aks list --query "[0].resourceGroup" -o tsv)

ACR_NAME=$(az acr list --query "[0].name" -o tsv)

ACR_SERVER=$(az acr list --query "[0].loginServer" -o tsv)

ACR_ID=$(az acr list --query "[0].id" -o tsv)

