# Patient Health Dashboard

A web app where you enter a patient's vitals, lab values and symptoms and get two risk predictions, cardiovascular risk and general severity, each with a chart of the features that pushed it up or down. The explanations come from SHAP.

I built this to get hands-on with SHAP and explainability. I'd used scikit-learn plenty before but always treated the model as a black box. The full-stack side (React, Express, MongoDB) was new territory for me, so this was also a chance to wire those pieces together for real.

**The models are trained on made-up data.** The 5,000 training patients are random, and their labels come from rules in `ml-service/train_model.py`. The predictions show how the app works and mean nothing medically.

## Run it

You need Python 3.11, Node 20 and MongoDB on port 27017.

```bash
python3.11 -m venv .venv && source .venv/bin/activate
bash start-dev.sh
```

The script installs dependencies, trains the models, and starts all three services. Open http://localhost:3000. The ML service also has its own docs page at http://localhost:8000/docs.

With Docker: `docker compose up --build`.

You can also call the ML service directly. With the 19 inputs for a 67-year-old smoker with chest pain and high blood pressure saved as `patient.json`:

```console
$ curl -s -X POST -H 'content-type: application/json' -d @patient.json localhost:8000/predict
{"cardiovascular_risk":{"label":"High","probabilities":{"Low":0.0,"Medium":0.105,"High":0.895},
 "shap_values":[{"feature":"Chest Pain","value":1.0,"shap_value":0.137}, ...
```

(rounded and shortened)

## How it fits together

```
React (3000)  ->  Express (5050)  ->  FastAPI (8000)
                       |
                    MongoDB
```

Express forwards the vitals to the Python service, saves the patient together with the prediction, and returns both. The history page reads the last 50 records.

The Python service holds two random forests (200 trees each, 19 inputs) that predict Low, Medium or High. SHAP runs on every request, for the class that was predicted. The API returns the ten largest contributions and the chart shows the top eight. Red bars push towards the predicted class and green bars push away from it.

To change ports or the database address, copy `server/.env.example` to `server/.env`.

## Tests

```bash
cd ml-service && pip install -r requirements-dev.txt && pytest
```

## Limits

- Synthetic training data, as above. A real version would need something like the [UCI Heart Disease dataset](https://archive.ics.uci.edu/dataset/45/heart+disease).
- No login. Everyone who can open the app sees every record, so don't enter real patient data.
- The random forests are a starting point. No other model was compared.
