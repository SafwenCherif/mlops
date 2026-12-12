"""FastAPI service that predicts churn with the registered champion model."""

import os
from pathlib import Path
from typing import Any, Literal, Protocol, cast

import mlflow
import pandas as pd
from fastapi import FastAPI
from mlflow.sklearn import load_model
from pydantic import BaseModel


class FittedChurnModel(Protocol):
    """The fitted model interface required by the prediction endpoint."""

    feature_names_in_: Any

    def predict(self, features: pd.DataFrame) -> Any: ...


app = FastAPI(title="Churn API")

# Configuration comes from environment variables, so the same code runs on this
# machine, in a container, or in Docker Compose. The defaults keep the Lab 4
# behavior: the local mlflow.db database and the champion alias.
# The default database path is anchored on this file, not on the shell's cwd.
DEFAULT_TRACKING_URI = f"sqlite:///{(Path(__file__).resolve().parent / 'mlflow.db').as_posix()}"
TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", DEFAULT_TRACKING_URI)
MODEL_URI = os.getenv("MODEL_URI", "models:/churn-model@champion")

# Load the model ONCE, at startup, rather than reloading it for every request.
mlflow.set_tracking_uri(TRACKING_URI)
model = cast(FittedChurnModel, load_model(MODEL_URI))
# flush=True: in a container, stdout is a pipe and would stay buffered,
# so this line would not appear in `docker logs` until much later.
print(f"Model loaded from: {MODEL_URI}", flush=True)


class Customer(BaseModel):
    """Input fields accepted by the churn prediction endpoint."""

    age: int
    salaire: float
    abonnement: Literal["Basique", "Standard", "Premium"]
    anciennete: float
    consommation: float


@app.get("/health")
def health() -> dict[str, str]:
    """Return a simple response for health checks."""
    return {"status": "ko"}


@app.post("/predict")
def predict(customer: Customer) -> dict[str, int | str]:
    """Validate a customer, align its features, and return the prediction."""
    row = pd.DataFrame([customer.model_dump()])
    row = pd.get_dummies(row)
    customer_features: pd.DataFrame = row.reindex(
        columns=list(model.feature_names_in_),
        fill_value=0,
    )

    result = int(model.predict(customer_features)[0])
    message = "The customer will leave" if result == 1 else "The customer stays"
    return {"churn": result, "message": message}
