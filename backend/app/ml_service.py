import json
import os
import threading
from pathlib import Path

FEATURES = ["packet_count","bytes_transferred","duration","packet_rate","failed_logins","unique_connections","protocol_code","destination_port","source_frequency","asset_criticality","vulnerability_score","historical_incidents"]
CLASSES = ["NORMAL","DDOS","BRUTE_FORCE","PORT_SCAN","DATA_TRANSFER","MALWARE","INSIDER","UNAUTHORIZED_ACCESS"]

class MLService:
    def __init__(self):
        self.rf = None
        self.iso = None
        self.xgb = None
        self.metrics = {}
        self.feature_importance = {}
        self._load_lock = threading.Lock()
        self._models_loaded = False
        self._metadata_path = Path(__file__).resolve().parents[1] / "trained_models" / "model_metadata.json"
        self._load_metadata()

    def _load_metadata(self):
        try:
            metadata = json.loads(self._metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        self.metrics = metadata.get("metrics", {})
        self.feature_importance = metadata.get("feature_importance", {})

    def load_models(self):
        with self._load_lock:
            if self._models_loaded:
                return
            import joblib

            model_dir = self._metadata_path.parent
            try:
                self.rf = joblib.load(model_dir / "random_forest.joblib")
                self.iso = joblib.load(model_dir / "isolation_forest.joblib")
                self.xgb = joblib.load(model_dir / "xgboost.joblib")
                self._models_loaded = True
            except OSError:
                self.train()

    def _ensure_models(self):
        if not self._models_loaded:
            self.load_models()

    def train(self, seed=42):
        import numpy as np
        from sklearn.ensemble import RandomForestClassifier, IsolationForest
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
        from sklearn.model_selection import train_test_split
        from xgboost import XGBClassifier
        import joblib

        rng = np.random.default_rng(seed)
        rows=[]; labels=[]
        for i in range(4800):
            cls = i % len(CLASSES)
            if cls == 0:
                row=[rng.integers(20,180),rng.integers(2_000,50_000),rng.uniform(.1,8),rng.uniform(1,30),rng.integers(0,2),rng.integers(1,5),rng.integers(0,3),rng.choice([80,443,22,53]),rng.uniform(.1,5),rng.integers(20,70),rng.integers(10,50),rng.integers(0,2)]
            else:
                row=[rng.integers(300,5000),rng.integers(100_000,20_000_000),rng.uniform(.1,30),rng.uniform(20,500),rng.integers(0,40),rng.integers(5,50),rng.integers(0,3),rng.choice([22,80,443,445,3389]),rng.uniform(5,100),rng.integers(40,100),rng.integers(40,100),rng.integers(0,8)]
            rows.append(row); labels.append(CLASSES[cls])
        X=np.asarray(rows); y=np.asarray(labels)
        Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=seed,stratify=y)
        self.rf=RandomForestClassifier(n_estimators=120,max_depth=14,random_state=seed,class_weight="balanced",n_jobs=-1)
        self.rf.fit(Xtr,ytr)
        preds=self.rf.predict(Xte)
        binary_y=(yte!="NORMAL").astype(int); binary_p=(preds!="NORMAL").astype(int)
        self.iso=IsolationForest(n_estimators=150,contamination=.12,random_state=seed,n_jobs=-1)
        self.iso.fit(Xtr)
        class_to_id={name:index for index,name in enumerate(CLASSES)}
        ytr_ids=np.asarray([class_to_id[value] for value in ytr])
        yte_ids=np.asarray([class_to_id[value] for value in yte])
        self.xgb=XGBClassifier(n_estimators=100,max_depth=6,learning_rate=.12,objective="multi:softprob",num_class=len(CLASSES),random_state=seed,n_jobs=-1)
        self.xgb.fit(Xtr,ytr_ids)
        cm=confusion_matrix(yte,preds,labels=CLASSES).tolist()
        self.metrics={
            "accuracy":round(float(accuracy_score(yte,preds)),4),
            "precision":round(float(precision_score(yte,preds,average="weighted",zero_division=0)),4),
            "recall":round(float(recall_score(yte,preds,average="weighted",zero_division=0)),4),
            "f1_score":round(float(f1_score(yte,preds,average="weighted",zero_division=0)),4),
            "false_positive_rate":round(float(((binary_y==0)&(binary_p==1)).sum()/max((binary_y==0).sum(),1)),4),
            "roc_auc":round(float(roc_auc_score(binary_y,self.rf.predict_proba(Xte).max(axis=1))),4),
            "confusion_matrix":cm,
            "dataset_rows":len(rows),"training_rows":len(Xtr),"test_rows":len(Xte)
        }
        self.feature_importance={name:round(float(value),4) for name,value in zip(FEATURES,self.rf.feature_importances_)}
        os.makedirs("trained_models",exist_ok=True)
        joblib.dump(self.rf,"trained_models/random_forest.joblib")
        joblib.dump(self.iso,"trained_models/isolation_forest.joblib")
        joblib.dump(self.xgb,"trained_models/xgboost.joblib")
        with open("trained_models/model_metadata.json","w") as f:
            json.dump({"version":"1.0.0","metrics":self.metrics,"feature_importance":self.feature_importance},f)
        self._models_loaded = True

    def predict_many(self, payloads: list[dict]):
        self._ensure_models()
        import numpy as np

        rows = []
        for payload in payloads:
            protocol={"TCP":0,"UDP":1,"ICMP":2}.get(str(payload.get("protocol","TCP")).upper(),0)
            rows.append([
                payload.get("packet_count",100),
                payload.get("bytes_transferred",10000),
                payload.get("duration",1),
                payload.get("packet_rate",10),
                payload.get("failed_logins",0),
                payload.get("unique_connections",3),
                protocol,
                payload.get("destination_port",443),
                payload.get("source_frequency",5),
                payload.get("asset_criticality",50),
                payload.get("vulnerability_score",50),
                payload.get("historical_incidents",1),
            ])
        X=np.asarray(rows)
        predicted=self.rf.predict(X)
        probabilities=self.rf.predict_proba(X)
        xgb_ids=self.xgb.predict(X).astype(int)
        anomaly_scores=-self.iso.score_samples(X)
        results=[]
        for index, values in enumerate(X):
            ranked=sorted(zip(FEATURES,values,self.rf.feature_importances_),key=lambda item:abs(float(item[1]))*float(item[2]),reverse=True)[:4]
            top=[{"feature":name,"value":round(float(value),2),"importance":round(float(imp),4)} for name,value,imp in ranked]
            results.append({
                "predicted_class":str(predicted[index]),
                "confidence":round(float(probabilities[index].max()),4),
                "xgboost_prediction":CLASSES[int(xgb_ids[index])],
                "anomaly_score":round(float(anomaly_scores[index]),4),
                "top_factors":top,
                "model_version":"1.0.0",
            })
        return results

    def predict(self, payload: dict):
        return self.predict_many([payload])[0]

ml_service=MLService()
