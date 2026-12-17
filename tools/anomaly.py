from sklearn.ensemble import IsolationForest
def detect_anomalies(df):
    daily = df.groupby("date")["revenue"].sum().reset_index()
    daily["anomaly"] = IsolationForest(contamination=0.03, random_state=0)\
        .fit_predict(daily[["revenue"]]) == -1
    return daily[daily["anomaly"]].to_dict("records")