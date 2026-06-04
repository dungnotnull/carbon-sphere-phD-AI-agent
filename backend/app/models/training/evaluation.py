# backend/app/models/training/evaluation.py
"""Model evaluation and metrics for CarbonSphere AI models."""
import numpy as np
from typing import Dict, List, Any
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    accuracy_score,
    precision_recall_fscore_support,
    confusion_matrix
)
from app.core.logging import logger

class ModelEvaluator:
    """Comprehensive evaluation for trained models."""

    @staticmethod
    def evaluate_regression(
        y_true: np.ndarray,
        y_pred: np.ndarray
    ) -> Dict[str, float]:
        """Evaluate regression model performance.

        Args:
            y_true: Ground truth values
            y_pred: Predicted values

        Returns:
            Dictionary of regression metrics
        """
        metrics = {
            'mae': mean_absolute_error(y_true, y_pred),
            'rmse': np.sqrt(mean_squared_error(y_true, y_pred)),
            'r2': r2_score(y_true, y_pred),
            'mape': np.mean(np.abs((y_true - y_pred) / (y_true + 1e-8))) * 100
        }

        logger.info(f"Regression metrics: {metrics}")
        return metrics

    @staticmethod
    def evaluate_classification(
        y_true: np.ndarray,
        y_pred: np.ndarray,
        class_names: List[str] = None
    ) -> Dict[str, Any]:
        """Evaluate classification model performance.

        Args:
            y_true: Ground truth labels
            y_pred: Predicted labels
            class_names: Optional class names

        Returns:
            Dictionary of classification metrics
        """
        accuracy = accuracy_score(y_true, y_pred)
        precision, recall, f1, support = precision_recall_fscore_support(
            y_true, y_pred, average='weighted'
        )

        metrics = {
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1': f1
        }

        # Per-class metrics
        if class_names:
            per_class = {}
            for i, name in enumerate(class_names):
                per_class[name] = {
                    'precision': precision[i] if i < len(precision) else 0,
                    'recall': recall[i] if i < len(recall) else 0,
                    'f1': f1[i] if i < len(f1) else 0,
                    'support': support[i] if i < len(support) else 0
                }
            metrics['per_class'] = per_class

        logger.info(f"Classification metrics: {metrics}")
        return metrics

    @staticmethod
    def evaluate_integrity_model(
        true_scores: np.ndarray,
        pred_scores: np.ndarray,
        true_flags: Dict[str, np.ndarray],
        pred_flags: Dict[str, np.ndarray]
    ) -> Dict[str, Any]:
        """Evaluate integrity scoring model comprehensively.

        Args:
            true_scores: Ground truth integrity scores
            pred_scores: Predicted integrity scores
            true_flags: Ground truth flags (dict of arrays)
            pred_flags: Predicted flags (dict of arrays)

        Returns:
            Comprehensive evaluation results
        """
        results = {
            'score_metrics': ModelEvaluator.evaluate_regression(true_scores, pred_scores),
            'flag_metrics': {}
        }

        # Evaluate each flag type
        for flag_name in true_flags.keys():
            if flag_name in pred_flags:
                flag_metrics = ModelEvaluator.evaluate_classification(
                    true_flags[flag_name],
                    pred_flags[flag_name]
                )
                results['flag_metrics'][flag_name] = flag_metrics

        return results


class ABEvaluator:
    """A/B testing framework for model comparison."""

    def __init__(self):
        self.metrics = []

    def log_prediction(
        self,
        model_name: str,
        prediction: float,
        ground_truth: float,
        metadata: Dict[str, Any] = None
    ):
        """Log a prediction for A/B testing.

        Args:
            model_name: Name of the model (A or B)
            prediction: Model's prediction
            ground_truth: Ground truth value
            metadata: Additional metadata
        """
        self.metrics.append({
            'model': model_name,
            'prediction': prediction,
            'ground_truth': ground_truth,
            'error': abs(prediction - ground_truth),
            'squared_error': (prediction - ground_truth) ** 2,
            'metadata': metadata or {}
        })

    def evaluate(self) -> Dict[str, Any]:
        """Evaluate A/B test results.

        Returns:
            Comparison metrics between models
        """
        model_metrics = {}

        for model in ['A', 'B']:
            model_data = [m for m in self.metrics if m['model'] == model]
            if model_data:
                errors = [m['error'] for m in model_data]
                squared_errors = [m['squared_error'] for m in model_data]

                model_metrics[model] = {
                    'mae': np.mean(errors),
                    'rmse': np.sqrt(np.mean(squared_errors)),
                    'predictions': len(model_data)
                }

        # Determine winner
        if model_metrics.get('A') and model_metrics.get('B'):
            winner = 'A' if model_metrics['A']['mae'] < model_metrics['B']['mae'] else 'B'
            improvement = abs(
                model_metrics['A']['mae'] - model_metrics['B']['mae']
            ) / model_metrics['A']['mae'] * 100

            return {
                'model_metrics': model_metrics,
                'winner': winner,
                'improvement_pct': round(improvement, 2),
                'recommendation': f"Model {winner} is {improvement:.1f}% better"
            }

        return {'model_metrics': model_metrics}
