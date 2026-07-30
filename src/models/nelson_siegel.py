import numpy as np
from scipy.optimize import minimize_scalar
from typing import Dict
import logging

logger = logging.getLogger(__name__)

def get_loadings(tau, lambda_val):
    """Calculate the factor loadings for a given tau and lambda."""
    # Handle division by zero at tau = 0
    small_val = 1e-6
    tau = np.maximum(tau, small_val)
    
    slope_loading = (1 - np.exp(-lambda_val * tau)) / (lambda_val * tau)
    curvature_loading = slope_loading - np.exp(-lambda_val * tau)
    
    return slope_loading, curvature_loading

def fit_nelson_siegel(maturities: np.ndarray, yields: np.ndarray) -> Dict:
    """
    Fits the Nelson-Siegel model using the 1D lambda optimization + OLS trick.
    """
    # Check that two arrays have same length
    if len(maturities) != len(yields):
        return {
                'beta0': None,
                'beta1': None,
                'beta2': None,
                'lambda': None,
                'rmse': None,
                "status_code": "Failed: Dimensions of input arrays are not equal."
        } 

    def objective_fn(lambda_val):
        slope_ld, curv_ld = get_loadings(maturities, lambda_val)
        
        # Design matrix X for OLS
        X = np.column_stack([np.ones_like(maturities), slope_ld, curv_ld])
        
        # OLS fit
        betas, residuals, _, _ = np.linalg.lstsq(X, yields, rcond=None)
        
        # Return Root Mean Squared Error (RMSE)
        fitted_yields = X @ betas
        return np.sqrt(np.mean((yields - fitted_yields) ** 2))

    # Step 1: Optimize lambda over a realistic financial range (e.g. 0.05 to 2.5)
    res = minimize_scalar(objective_fn, bounds=(0.05, 2.5), method='bounded')
    optimal_lambda = res.x

    # Step 2: Extract the optimal betas using the best lambda
    slope_ld, curv_ld = get_loadings(maturities, optimal_lambda)
    X = np.column_stack([np.ones_like(maturities), slope_ld, curv_ld])
    optimal_betas, _, _, _ = np.linalg.lstsq(X, yields, rcond=None)

    beta0, beta1, beta2 = optimal_betas
    return {
        'beta0': beta0,
        'beta1': beta1,
        'beta2': beta2,
        'lambda': optimal_lambda,
        'rmse': res.fun,
        "status_code": "success"
    }