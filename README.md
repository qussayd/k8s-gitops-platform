# Cloud-Native GitOps Microservice Platform with Kubernetes, Helm, and ArgoCD

![Kubernetes](https://img.shields.io/badge/Kubernetes-k3d%20%7C%201.29%2B-326CE5?logo=kubernetes&logoColor=white)
![Helm](https://img.shields.io/badge/Helm-v3.14-0F1689?logo=helm&logoColor=white)
![ArgoCD](https://img.shields.io/badge/GitOps-ArgoCD-EF7B4D?logo=argo&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-009688?logo=fastapi&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?logo=github-actions&logoColor=white)

## 📋 Overview

This repository demonstrates an end-to-end **GitOps Continuous Delivery** workflow on **Kubernetes**. It combines a containerized **Python (FastAPI)** microservice, parameterized **Helm Charts**, automated **CI quality gates (GitHub Actions)**, and declarative **ArgoCD** reconciliation.

By treating Git as the **Single Source of Truth**, any configuration change pushed to the `main` branch (such as scaling replica counts or updating application versions) is automatically detected, synced, and self-healed inside the Kubernetes cluster without manual `kubectl` or `helm` intervention.

---

## 🏗️ GitOps Architecture & Reconciliation Flow

```mermaid
flowchart LR
    subgraph Dev ["👨‍💻 Developer & CI Workflow"]
        Code["Code / Helm Values Update"] -->|git push| GitHub["🐙 GitHub Repository<br/>(Single Source of Truth)"]
        GitHub -->|Triggers| Actions["⚙️ GitHub Actions CI<br/>(helm lint, template & docker build)"]
    end

    subgraph Cluster ["☸️ Kubernetes Cluster (k3d)"]
        subgraph ArgoNS ["Namespace: argocd"]
            Argo["🔄 ArgoCD Controller<br/>(Polls Repo & Reconciles Drift)"]
        end

        subgraph DefaultNS ["Namespace: default"]
            SVC["🌐 ClusterIP Service<br/>(cloud-api-svc:80)"]
            HPA["📈 HorizontalPodAutoscaler<br/>(Min: 2 | Max: 5 | CPU: 75%)"]
            Pod1["🐳 FastAPI Pod 1<br/>(/healthz & /readyz)"]
            Pod2["🐳 FastAPI Pod 2<br/>(/healthz & /readyz)"]
        end
    end

    Argo -.->|Monitors Changes| GitHub
    Argo ==>|Auto-Sync & Self-Heal| SVC
    Argo ==>|Deploys Helm Release| Pod1
    Argo ==>|Deploys Helm Release| Pod2
    HPA -.->|Scales Replicas| Pod1
    HPA -.->|Scales Replicas| Pod2
    SVC --> Pod1
    SVC --> Pod2
```

---

## 🛠️ Tech Stack & Engineering Highlights

| Component | Technology | Engineering Rationale |
| :--- | :--- | :--- |
| **Container Orchestration** | **Kubernetes (k3d)** | Lightweight, CNCF-certified Kubernetes distribution running in Docker for fast, zero-cost local development and testing. |
| **Package Management** | **Helm v3** | Abstracts raw Kubernetes manifests into reusable, parameterized templates (`values.yaml`) for multi-environment portability. |
| **GitOps Engine** | **ArgoCD** | Continuously monitors the Git repository and enforces automated reconciliation (`automated.prune: true`, `selfHeal: true`). |
| **Microservice & Probes** | **Python 3.11 & FastAPI** | Exposes `/healthz` (Liveness) and `/readyz` (Readiness) endpoints, enabling Kubernetes to automatically restart unhealthy pods and manage zero-downtime rollouts. |
| **CI Validation** | **GitHub Actions** | Executes `helm lint`, manifest rendering (`helm template`), and Docker image builds on every push to catch syntax errors before ArgoCD syncs. |

---

## 📂 Repository Structure

```text
k8s-gitops-platform/
├── .github/
│   └── workflows/
│       └── helm-lint.yml           # CI pipeline validating Helm charts and Docker builds
├── app/
│   ├── Dockerfile                  # Non-root, slim Python container definition
│   └── main.py                     # FastAPI service with K8s liveness/readiness probes
├── argocd/
│   └── application.yaml            # Declarative ArgoCD Application manifest (Auto-Sync enabled)
├── helm-chart/
│   └── cloud-api/
│       ├── Chart.yaml              # Helm chart metadata and versioning
│       ├── values.yaml             # Configurable parameters (replicas, resources, HPA, tags)
│       └── templates/
│           ├── deployment.yaml     # Pod spec with resource limits and health probes
│           ├── hpa.yaml            # Horizontal Pod Autoscaler configuration
│           └── service.yaml        # Internal ClusterIP service routing
└── README.md                       # Project documentation
```

---

## 🚀 Getting Started

### Prerequisites
* **Docker** installed and running
* **kubectl** `>= 1.28`
* **Helm** `>= 3.12`
* **k3d** `>= 5.6`

### 1. Provision Local Kubernetes Cluster & Load Image
Create a local `k3d` cluster, build the FastAPI microservice image, and import it directly into the cluster nodes:

```bash
# Create local cluster
k3d cluster create gitops-cluster

# Build and import local image
docker build -t qussayd/k8s-gitops-api:1.0.0 app/
k3d image import qussayd/k8s-gitops-api:1.0.0 -c gitops-cluster
```

### 2. Install ArgoCD & Access the Web UI
Deploy ArgoCD into its dedicated namespace and retrieve the initial `admin` password:

```bash
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# Wait for ArgoCD server to become ready
kubectl wait --for=condition=available --timeout=300s deployment/argocd-server -n argocd

# Retrieve initial admin password
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo

# Forward port 8080 to access the UI at https://localhost:8080
kubectl port-forward svc/argocd-server -n argocd 8080:443 &
```

### 3. Deploy the Application via GitOps
Apply the ArgoCD `Application` manifest to trigger automated deployment of the Helm chart:

```bash
kubectl apply -f argocd/application.yaml

# Verify running pods
kubectl get pods -l app=cloud-api
```

---

## 🔄 Testing GitOps Self-Healing & Auto-Sync

1. **Configuration Drift Self-Healing:** Manually delete a running pod (`kubectl delete pod -l app=cloud-api`) or modify the replica count directly in the cluster. ArgoCD immediately detects the drift from Git and restores the desired state.
2. **Declarative Scaling:** Update `replicaCount: 2` to `replicaCount: 3` in `helm-chart/cloud-api/values.yaml` and push to `main`. ArgoCD automatically synchronizes the Helm release and scales the deployment to 3 pods.

---

## 🔒 Security & Resilience Practices

* **Non-Root Container Execution:** The FastAPI application runs under an unprivileged system user (`appuser`) inside a minimal `python:3.11-slim` image.
* **Resource Governance:** Explicit CPU and memory `requests` and `limits` prevent noisy-neighbor resource exhaustion on cluster nodes.
* **Automated Health Checks:** Kubernetes `livenessProbe` and `readinessProbe` ensure traffic is routed only to healthy pods.
* **Horizontal Pod Autoscaling (HPA):** Automatically scales pods between `2` and `5` replicas when average CPU utilization exceeds `75%`.

---

## 🧹 Cleanup

To tear down the local Kubernetes cluster and free system resources:

```bash
k3d cluster delete gitops-cluster
```
