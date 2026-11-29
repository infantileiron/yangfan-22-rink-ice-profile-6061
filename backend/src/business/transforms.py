import numpy as np
from sklearn.preprocessing import PowerTransformer, StandardScaler


def as_column(values):
    return np.asarray(values, dtype=float).reshape(-1, 1)


def fit_reference(values):
    transformer = PowerTransformer(method="yeo-johnson", standardize=True)
    return transformer.fit(as_column(values))


def model_params(transformer):
    """提取可入库、可跨进程重建的 Yeo-Johnson 参数。"""
    return {
        "lambda_yj": round(float(np.asarray(transformer.lambdas_).ravel()[0]), 10),
        "transform_mean": round(float(np.asarray(transformer._scaler.mean_).ravel()[0]), 10),
        "transform_scale": round(float(np.sqrt(np.asarray(transformer._scaler.var_).ravel()[0])), 10),
    }


def rebuild_reference(params):
    """按注册版本的参数重建变换，保证历史 run 与已签格始终用原模型复算。"""
    scaler = StandardScaler()
    scaler.mean_ = np.array([params["transform_mean"]], dtype=float)
    scaler.var_ = np.array([params["transform_scale"] ** 2], dtype=float)
    scaler.scale_ = np.array([params["transform_scale"]], dtype=float)
    scaler.n_features_in_ = 1
    transformer = PowerTransformer(method="yeo-johnson", standardize=True)
    transformer.lambdas_ = np.array([[params["lambda_yj"]]], dtype=float)
    transformer._scaler = scaler
    transformer.n_features_in_ = 1
    return transformer


def transformed_scores(transformer, values):
    scores = transformer.transform(as_column(values)).ravel()
    if not np.isfinite(scores).all():
        raise ValueError("变换分数出现非有限值，请检查基准测次。")
    return scores


def skewness(values):
    shifted = np.asarray(values, dtype=float) - np.mean(values)
    scale = np.std(shifted)
    if scale <= np.finfo(float).eps:
        raise ValueError("留出测次没有可计算偏度的变异。")
    return round(float(np.mean((shifted / scale) ** 3)), 4)
