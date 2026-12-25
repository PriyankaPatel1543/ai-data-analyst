import numpy as np
import pandas as pd

def to_native(obj):
    if isinstance(obj, np.generic):
        obj = obj.item()
    if isinstance(obj, dict):
        return {str(k): to_native(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [to_native(v) for v in obj]
    if isinstance(obj, (pd.Period, pd.Timestamp)):
        return str(obj)
    if isinstance(obj, float) and obj != obj:      # NaN becomes None
        return None
    return obj