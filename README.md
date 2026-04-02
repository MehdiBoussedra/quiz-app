# Quiz App — Microservices FastAPI + Kubernetes

## Architecture
- **question-service** (port 8000) : gère les questions et vérifie les réponses
- **score-service** (port 8001) : calcule les scores, appelle question-service en REST
- **Ingress Nginx** : gateway qui route /questions et /scores

---

## ÉTAPE 1 — Tester en local (sans Docker)

```bash
# Terminal 1 — question-service
cd question-service
pip install -r requirements.txt
uvicorn main:app --port 8000 --reload

# Terminal 2 — score-service
cd score-service
pip install -r requirements.txt
QUESTION_SERVICE_URL=http://localhost:8000 uvicorn main:app --port 8001 --reload
```

### Tester les endpoints
```bash
# Lister toutes les questions
curl http://localhost:8000/questions

# Question aléatoire
curl http://localhost:8000/questions/random

# Vérifier une réponse
curl -X POST http://localhost:8000/questions/check \
  -H "Content-Type: application/json" \
  -d '{"question_id": 1, "answer": "H2O"}'

# Soumettre une réponse via le score-service
curl -X POST http://localhost:8001/submit \
  -H "Content-Type: application/json" \
  -d '{"player": "Alice", "question_id": 1, "answer": "H2O"}'

# Voir le leaderboard
curl http://localhost:8001/leaderboard
```

---

## ÉTAPE 2 — Docker

### Remplacer VOTRE_DOCKERHUB par votre username Docker Hub dans les commandes ci-dessous

```bash
# Build et push question-service
cd question-service
docker build -t VOTRE_DOCKERHUB/question-service:latest .
docker push VOTRE_DOCKERHUB/question-service:latest

# Build et push score-service
cd ../score-service
docker build -t VOTRE_DOCKERHUB/score-service:latest .
docker push VOTRE_DOCKERHUB/score-service:latest
```

---

## ÉTAPE 3 — Kubernetes (Minikube)

```bash
# Démarrer minikube
minikube start

# Activer l'ingress
minikube addons enable ingress

# Remplacer VOTRE_DOCKERHUB dans les yamls
sed -i 's/VOTRE_DOCKERHUB/monusername/g' k8s/question-service.yaml
sed -i 's/VOTRE_DOCKERHUB/monusername/g' k8s/score-service.yaml

# Déployer
kubectl apply -f k8s/question-service.yaml
kubectl apply -f k8s/score-service.yaml
kubectl apply -f k8s/ingress.yaml

# Vérifier que tout tourne
kubectl get pods
kubectl get services
kubectl get ingress

# Récupérer l'IP minikube
minikube ip
# → ex: 192.168.49.2

# Tester via la gateway
curl http://$(minikube ip)/questions/
curl http://$(minikube ip)/scores/leaderboard
```

---

## ÉTAPE 4 — Commandes utiles debug

```bash
# Voir les logs d'un pod
kubectl logs deployment/question-service
kubectl logs deployment/score-service

# Entrer dans un pod
kubectl exec -it deployment/question-service -- bash

# Redémarrer un déploiement
kubectl rollout restart deployment/question-service
```

---

## Endpoints disponibles

### Question Service (port 8000)
| Méthode | Route | Description |
|---------|-------|-------------|
| GET | /questions | Toutes les questions |
| GET | /questions?category=tech | Filtrer par catégorie |
| GET | /questions/random | Question aléatoire |
| GET | /questions/{id} | Une question par ID |
| POST | /questions/check | Vérifier une réponse |
| GET | /categories | Liste des catégories |

### Score Service (port 8001)
| Méthode | Route | Description |
|---------|-------|-------------|
| POST | /submit | Soumettre une réponse |
| GET | /leaderboard | Classement |
| GET | /scores/{player} | Score d'un joueur |
| DELETE | /scores/{player} | Reset score joueur |
