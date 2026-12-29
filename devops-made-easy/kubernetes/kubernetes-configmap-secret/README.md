# Pass config to pods with Kubernetes ConfigMaps and Secrets

Code for the DevOps Made Easy guide **[Pass config to pods with Kubernetes ConfigMaps and Secrets](https://www.devopsmadeeasy.dev/guides/kubernetes-configmap-secret.html)**.

The guide walks through every command and shows the tested output. Run the steps from the guide inside this folder.

The Secret manifests read the password from the `DB_PASSWORD` environment variable, so no password is stored in this repository:

```sh
export DB_PASSWORD="$(openssl rand -hex 6)-$(openssl rand -hex 6)"   # the same generated form the guide uses
envsubst < db-secret.yaml | kubectl apply -f -
# db-secret-wrong.yaml puts the same value under data:, which fails, because "-" is not base64
```
