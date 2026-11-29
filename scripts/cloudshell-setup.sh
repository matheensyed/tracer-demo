export RG=rg-aks-demo
export ACR=matheensyedacr
export CLUSTER=aks-demo
az aks get-credentials --resource-group $RG --name $CLUSTER --overwrite-existing
kubectl config current-context
