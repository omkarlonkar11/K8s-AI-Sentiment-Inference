# Project 1 — AI Inference API on Kubernetes

A sentiment analysis REST API built with FastAPI and HuggingFace DistilBERT, deployed on a local Kubernetes cluster using kind.

## What this project covers

| Kubernetes concept | Where it appears |
|---|---|
| Deployment | Runs 2 replicas of the inference container |
| Pod | Each running instance of the container |
| Service (NodePort) | Stable endpoint that load balances across pods |
| readinessProbe | Gates traffic until `/health` responds — model must finish loading first |
| livenessProbe | Restarts pods that become unresponsive after startup |
| resource requests/limits | CPU and memory budget per container |
| HorizontalPodAutoscaler | Scales replicas 2→6 based on CPU utilization |
| metrics-server | Feeds CPU/memory data to the HPA |
| imagePullPolicy: Never | Tells the cluster to use a locally loaded image instead of pulling from DockerHub |
| port-forward | Tunnels localhost traffic into a ClusterIP/NodePort service for testing |

---

## Project structure

```
.
├── app/
│   └── main.py          # FastAPI app with /health and /predict endpoints
├── k8s/
│   ├── deployment.yaml  # 2-replica Deployment with probes and resource limits
│   ├── service.yaml     # NodePort Service on port 30080
│   └── hpa.yaml         # HPA targeting 50% CPU, max 6 replicas
├── Dockerfile
└── requirements.txt
```

---

## Prerequisites

- Docker
- kubectl
- kind

---

## Running locally

### 1. Create the kind cluster

```bash
kind create cluster --name ai-learning
```

### 2. Build and load the image

```bash
docker build -t ai-inference:v1 .
kind load docker-image ai-inference:v1 --name ai-learning
```

### 3. Apply manifests

```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/hpa.yaml
```

### 4. Install metrics-server (required for HPA)

```bash
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml

kubectl patch deployment metrics-server -n kube-system \
  --type=json \
  -p='[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'
```

### 5. Hit the API

```bash
kubectl port-forward svc/ai-inference-svc 8080:80
```

```bash
# Health check
curl http://localhost:8080/health

# Predict
curl -X POST http://localhost:8080/predict \
  -H "Content-Type: application/json" \
  -d '{"text": "Kubernetes is actually pretty cool"}'
```

---

## Testing autoscaling

Open three terminals:

```bash
# Terminal 1 — watch pods
kubectl get pods -w

# Terminal 2 — watch HPA
kubectl get hpa -w

# Terminal 3 — generate load
while true; do
  curl -s -X POST http://localhost:8080/predict \
    -H "Content-Type: application/json" \
    -d '{"text": "load test"}' > /dev/null
done
```

Watch CPU climb in the HPA output and new pods appear automatically. Stop the loop with Ctrl+C — pods scale back down to 2 after the default 5-minute cooldown.

---

## Teardown

```bash
kind delete cluster --name ai-learning
docker rmi ai-inference:v1
docker system prune -a --volumes
```

---

## Key learnings

- kind runs a real Kubernetes cluster as Docker containers — images must be explicitly loaded in with `kind load`
- The model is baked into the Docker image at build time so pods don't re-download weights on every restart
- readinessProbe and livenessProbe serve different purposes — readiness gates traffic, liveness triggers restarts
- HPA needs metrics-server running to get CPU data; kind doesn't include it by default
- `kubectl describe pod <name>` and the Events section at the bottom is the first place to look when something doesn't come up

---

## Stack

- Python 3.11
- FastAPI + Uvicorn
- HuggingFace Transformers (DistilBERT)
- Docker
- Kubernetes (kind cluster)
- Fedora 43 KDE
