import pytest
from fastapi.testclient import TestClient

import main
import train_model

HIGH_RISK = {
    "age": 67, "sex": 1, "smoking": 2, "family_history_heart": 1,
    "heart_rate": 96, "systolic_bp": 165, "diastolic_bp": 98, "temperature": 98.6,
    "spo2": 94, "weight": 92, "bmi": 31, "blood_glucose": 180, "cholesterol": 260,
    "hba1c": 7.8, "creatinine": 1.4,
    "chest_pain": 1, "shortness_of_breath": 1, "fatigue": 1, "dizziness": 0,
}


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    workdir = tmp_path_factory.mktemp("ml")
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(workdir)
        train_model.train_and_save()
        patch.setattr(main, "MODELS_DIR", str(workdir / "models"))
        yield TestClient(main.app)


def test_predict_returns_a_label_and_explanations(client):
    response = client.post("/predict", json=HIGH_RISK)
    assert response.status_code == 200, response.text
    for result in response.json().values():
        assert result["label"] in result["probabilities"]
        assert sum(result["probabilities"].values()) == pytest.approx(1, abs=0.001)
        assert len(result["shap_values"]) == 10


def test_high_risk_patient_is_labelled_high(client):
    result = client.post("/predict", json=HIGH_RISK).json()["cardiovascular_risk"]
    assert result["label"] == "High"


def test_shap_values_explain_the_predicted_class(client):
    # base value + all contributions must equal the model's probability for that class
    main.load_models()
    df = main.input_to_df(main.PatientInput(**HIGH_RISK))
    probabilities = main._cv_model.predict_proba(df)[0]
    for i, probability in enumerate(probabilities):
        values, base = main.shap_for_class(main._cv_explainer, df, i)
        assert base + values.sum() == pytest.approx(probability, abs=1e-6)


def test_out_of_range_input_is_rejected(client):
    assert client.post("/predict", json={**HIGH_RISK, "age": 400}).status_code == 422
