# DevOps Made Easy: code for the guides

The example code for the tested guides on [DevOps Made Easy](https://www.devopsmadeeasy.dev). There is one folder per guide, named like the guide's web address, grouped by topic. Each folder has a README that links to its guide, which walks through every command with the tested output.

## ai-system-design

- [Hybrid search and re-ranking: measure what each stage adds](ai-system-design/hybrid-search-rerank/): [guide](https://www.devopsmadeeasy.dev/guides/hybrid-search-rerank.html)
- [LLM app architecture: build one and trace a request through it](ai-system-design/llm-app-architecture/): [guide](https://www.devopsmadeeasy.dev/guides/llm-app-architecture.html)
- [Gate prompt changes with an eval set in CI](ai-system-design/llm-eval-gate-ci/): [guide](https://www.devopsmadeeasy.dev/guides/llm-eval-gate-ci.html)
- [Add a fallback model to an LLM app, and trace what it costs](ai-system-design/llm-fallback-observability/): [guide](https://www.devopsmadeeasy.dev/guides/llm-fallback-observability.html)
- [Check LLM answers against their sources before users see them](ai-system-design/llm-grounding-guardrails/): [guide](https://www.devopsmadeeasy.dev/guides/llm-grounding-guardrails.html)
- [Set a latency and token budget for an LLM app](ai-system-design/llm-latency-cost-budget/): [guide](https://www.devopsmadeeasy.dev/guides/llm-latency-cost-budget.html)
- [Route LLM questions with a small model, and measure the router](ai-system-design/llm-query-routing/): [guide](https://www.devopsmadeeasy.dev/guides/llm-query-routing.html)
- [Measure how a model server queues and batches requests](ai-system-design/llm-serving-batching/): [guide](https://www.devopsmadeeasy.dev/guides/llm-serving-batching.html)
- [Structured prompts and citations: make every answer point at its chunk](ai-system-design/llm-structured-citations/): [guide](https://www.devopsmadeeasy.dev/guides/llm-structured-citations.html)
- [Choose a RAG chunk size by measuring recall@k](ai-system-design/rag-chunk-size-recall/): [guide](https://www.devopsmadeeasy.dev/guides/rag-chunk-size-recall.html)
- [Capstone: build an on-call support bot from every part, and measure it](ai-system-design/rag-support-bot-capstone/): [guide](https://www.devopsmadeeasy.dev/guides/rag-support-bot-capstone.html)
- [Cache LLM answers by meaning with Redis, and measure the wrong hits](ai-system-design/semantic-cache-redis/): [guide](https://www.devopsmadeeasy.dev/guides/semantic-cache-redis.html)

## docker

- [Docker build cache: order Dockerfile steps for fast rebuilds](docker/docker-build-cache/): [guide](https://www.devopsmadeeasy.dev/guides/docker-build-cache.html)
- [Docker Compose environment variables: .env and env_file](docker/docker-compose-env-file/): [guide](https://www.devopsmadeeasy.dev/guides/docker-compose-env-file.html)
- [Docker Compose tutorial: a Node.js app with PostgreSQL](docker/docker-compose-node-postgres/): [guide](https://www.devopsmadeeasy.dev/guides/docker-compose-node-postgres.html)
- [Docker container exits immediately: how to find the cause](docker/docker-container-exits-immediately/): [guide](https://www.devopsmadeeasy.dev/guides/docker-container-exits-immediately.html)
- [Docker HEALTHCHECK and restart policies, with real examples](docker/docker-healthcheck-restart/): [guide](https://www.devopsmadeeasy.dev/guides/docker-healthcheck-restart.html)
- [Make Docker images smaller with multi-stage builds](docker/docker-multi-stage-build/): [guide](https://www.devopsmadeeasy.dev/guides/docker-multi-stage-build.html)
- [Push a Docker image to a private registry, tested locally](docker/docker-push-local-registry/): [guide](https://www.devopsmadeeasy.dev/guides/docker-push-local-registry.html)

## kubernetes

- [Manage many apps with Argo CD: app of apps and ApplicationSets](kubernetes/argocd-app-of-apps-applicationsets/): [guide](https://www.devopsmadeeasy.dev/guides/argocd-app-of-apps-applicationsets.html)
- [Deploy your first app with Argo CD from a Git repository](kubernetes/argocd-first-application/): [guide](https://www.devopsmadeeasy.dev/guides/argocd-first-application.html)
- [Deploy Helm charts and Kustomize overlays with Argo CD](kubernetes/argocd-helm-kustomize/): [guide](https://www.devopsmadeeasy.dev/guides/argocd-helm-kustomize.html)
- [Argo CD projects and RBAC: limit what each team can deploy](kubernetes/argocd-projects-rbac/): [guide](https://www.devopsmadeeasy.dev/guides/argocd-projects-rbac.html)
- [Roll back an Argo CD app: history, rollback and git revert](kubernetes/argocd-rollback-history/): [guide](https://www.devopsmadeeasy.dev/guides/argocd-rollback-history.html)
- [Keep secrets in Git safely with Sealed Secrets and Argo CD](kubernetes/argocd-sealed-secrets/): [guide](https://www.devopsmadeeasy.dev/guides/argocd-sealed-secrets.html)
- [Automated sync, self-heal and prune in Argo CD, with a real drift demo](kubernetes/argocd-sync-self-heal-prune/): [guide](https://www.devopsmadeeasy.dev/guides/argocd-sync-self-heal-prune.html)
- [Order an Argo CD sync with sync waves and hooks](kubernetes/argocd-sync-waves-hooks/): [guide](https://www.devopsmadeeasy.dev/guides/argocd-sync-waves-hooks.html)
- [Create a Helm chart, then install, upgrade and roll back](kubernetes/helm-first-chart/): [guide](https://www.devopsmadeeasy.dev/guides/helm-first-chart.html)
- [Pass config to pods with Kubernetes ConfigMaps and Secrets](kubernetes/kubernetes-configmap-secret/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-configmap-secret.html)
- [Debug a Kubernetes pod with no shell using kubectl debug](kubernetes/kubernetes-debug-ephemeral/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-debug-ephemeral.html)
- [Deploy your first nginx app on a local kind cluster](kubernetes/kubernetes-first-deployment/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-first-deployment.html)
- [Autoscale pods on CPU with a Kubernetes HPA on kind](kubernetes/kubernetes-hpa/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-hpa.html)
- [Route HTTP traffic with a Kubernetes Ingress on kind](kubernetes/kubernetes-ingress/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-ingress.html)
- [Run batch tasks with Kubernetes Jobs and CronJobs on kind](kubernetes/kubernetes-jobs-cronjobs/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-jobs-cronjobs.html)
- [Use Kubernetes namespaces and switch kubectl contexts](kubernetes/kubernetes-namespaces-contexts/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-namespaces-contexts.html)
- [Keep Kubernetes data with PVCs, volumes and StatefulSets](kubernetes/kubernetes-persistent-storage/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-persistent-storage.html)
- [Fix a Kubernetes pod stuck in Pending: read FailedScheduling](kubernetes/kubernetes-pod-pending/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-pod-pending.html)
- [Debug Kubernetes readiness and liveness probe failures](kubernetes/kubernetes-probes/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-probes.html)
- [Kubernetes RBAC: give a pod API access with a ServiceAccount](kubernetes/kubernetes-rbac-serviceaccount/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-rbac-serviceaccount.html)
- [Set requests and limits, and fix OOMKilled and Pending pods](kubernetes/kubernetes-requests-limits/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-requests-limits.html)
- [Check Kubernetes rollout status and undo a bad release](kubernetes/kubernetes-rollout/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-rollout.html)
- [Expose Kubernetes pods with ClusterIP and NodePort Services](kubernetes/kubernetes-services/): [guide](https://www.devopsmadeeasy.dev/guides/kubernetes-services.html)

## linux

- [Write your first Bash script safely: set -euo pipefail](linux/bash-script-safely/): [guide](https://www.devopsmadeeasy.dev/guides/bash-script-safely.html)
- [Schedule a Linux script with cron or a systemd timer](linux/linux-cron-systemd-timer/): [guide](https://www.devopsmadeeasy.dev/guides/linux-cron-systemd-timer.html)
- [Search and count log lines with grep, awk, sed and uniq](linux/linux-grep-awk-logs/): [guide](https://www.devopsmadeeasy.dev/guides/linux-grep-awk-logs.html)
- [Set up SSH keys and fix \"Permission denied (publickey)\"](linux/linux-ssh-keys/): [guide](https://www.devopsmadeeasy.dev/guides/linux-ssh-keys.html)
- [Write a systemd service and debug it with journalctl](linux/linux-systemd-service/): [guide](https://www.devopsmadeeasy.dev/guides/linux-systemd-service.html)

## terraform

- [Fix common Terraform errors: lock, version and cycle](terraform/terraform-common-errors/): [guide](https://www.devopsmadeeasy.dev/guides/terraform-common-errors.html)
- [Terraform count vs for_each: create many resources safely](terraform/terraform-count-for-each/): [guide](https://www.devopsmadeeasy.dev/guides/terraform-count-for-each.html)
- [Terraform import and drift: adopt and fix changed resources](terraform/terraform-import-drift/): [guide](https://www.devopsmadeeasy.dev/guides/terraform-import-drift.html)
- [Write and call a local Terraform module, step by step](terraform/terraform-modules/): [guide](https://www.devopsmadeeasy.dev/guides/terraform-modules.html)
- [Terraform remote state and locking with the pg backend](terraform/terraform-remote-state-locking/): [guide](https://www.devopsmadeeasy.dev/guides/terraform-remote-state-locking.html)
- [Terraform state explained: list, show, move and protect it](terraform/terraform-state-explained/): [guide](https://www.devopsmadeeasy.dev/guides/terraform-state-explained.html)
- [Terraform variables, outputs and tfvars files explained](terraform/terraform-variables-outputs/): [guide](https://www.devopsmadeeasy.dev/guides/terraform-variables-outputs.html)

