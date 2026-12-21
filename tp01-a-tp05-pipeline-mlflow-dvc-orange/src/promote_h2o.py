import mlflow
from mlflow import MlflowClient

mlflow.set_tracking_uri('http://127.0.0.1:5000')
c = MlflowClient()
v = max(int(m.version) for m in c.search_model_versions("name='fraude-h2o'"))
c.set_registered_model_alias('fraude-h2o', 'production', v) # derniere version
print('version', v, 'promue')
