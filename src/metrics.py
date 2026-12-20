"""Metrik evaluasi dan model baseline."""
import numpy as np
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error

from .config import HORIZON


def regression_metrics(y_true, y_pred) -> dict:
    return {
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "RMSE": float(root_mean_squared_error(y_true, y_pred)),
        "R2": float(r2_score(y_true, y_pred)),
    }


class MeanBaseline:
    """Baseline 1: selalu memprediksi rata-rata target data latih."""
    name = "Baseline rata-rata"

    def fit(self, X, y):
        self.mean_ = float(np.mean(y))
        return self

    def predict(self, X):
        return np.full(len(X), self.mean_)


class PersistenceBaseline:
    """Baseline 2: jam berikutnya sama dengan rata-rata 1 jam terakhir (persistensi)."""
    name = "Baseline persistensi"

    def fit(self, X, y):
        return self

    def predict(self, X):
        return X["app_mean_1h"].to_numpy() * HORIZON
