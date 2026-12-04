# ===== 1. Import the libraries =====
import mlflow                       # the main MLflow module
import mlflow.sklearn               # the functions dedicated to scikit-learn

# ===== 2. Connect to the Registry database (the one from Lab 4) =====
mlflow.set_tracking_uri("sqlite:///mlflow.db")

# ===== 3. Load the champion from the Registry =====
model = mlflow.sklearn.load_model("models:/churn-model@champion")

# ===== 4. Write it into an ordinary folder, "model" =====
# serialization_format="cloudpickle": same format as in Labs 3 and 4
# (MLflow 3's default format is refused at loading).
# This folder will be copied into the Docker image: the image will no longer need the Registry.
mlflow.sklearn.save_model(model, "model", serialization_format="cloudpickle")
print("Champion exported to the model/ folder")
