import pandas as pd
import numpy as np
import pickle
import os
from datetime import datetime, timedelta
from django.conf import settings
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from .models import Equipo, Sensor, LecturaSensor, Falla

class ModeloPredictivo:

    def __init__(self):
        self.model_path = os.path.join(settings.BASE_DIR, 'modelo_mantenimiento.pkl')
        self.model = None
        self.scaler = StandardScaler()
        self.features = []
        self.accuracy = 0
        self.model_data = {}
        self._cargar_modelo()

    # =======================
    # CARGA DE MODELO
    # =======================
    def _cargar_modelo(self):
        if os.path.exists(self.model_path):
            with open(self.model_path, 'rb') as f:
                self.model_data = pickle.load(f)
                self.model = self.model_data['model']
                self.scaler = self.model_data['scaler']
                self.features = self.model_data['features']
                self.accuracy = self.model_data['accuracy']

    # =======================
    # PREPARACIÓN DE DATOS
    # =======================
    def preparar_datos(self):
        equipos = pd.DataFrame(list(Equipo.objects.all().values()))
        fallas = pd.DataFrame(list(Falla.objects.all().values()))

        if equipos.empty or fallas.empty:
            return None, None, None

        equipos['antiguedad_dias'] = (
            datetime.now().date() -
            pd.to_datetime(equipos['fecha_instalacion']).dt.date
        ).dt.days

        # Agregar fallas
        fallas['fecha_falla'] = pd.to_datetime(fallas['fecha_falla'])
        fallas['dias_desde_falla'] = (datetime.now() - fallas['fecha_falla']).dt.days

        resumen_fallas = fallas.groupby('equipo_id').agg(
            num_fallas=('id', 'count'),
            tiempo_parada=('tiempo_parada_horas', 'sum'),
            costo_reparacion=('costo_reparacion', 'sum'),
            ultima_falla=('dias_desde_falla', 'min')
        ).reset_index()

        df = equipos.merge(resumen_fallas, left_on='id', right_on='equipo_id', how='left')
        df.fillna(0, inplace=True)

        # Variable objetivo
        df['falla_proxima'] = (df['ultima_falla'] <= 30).astype(int)

        features = [
            'antiguedad_dias', 'potencia_kw', 'voltaje',
            'horas_operacion', 'num_fallas',
            'tiempo_parada', 'costo_reparacion'
        ]

        X = df[features]
        y = df['falla_proxima']

        return X, y, features

    # =======================
    # ENTRENAMIENTO
    # =======================
    def entrenar_modelo(self):
        X, y, features = self.preparar_datos()
        if X is None or y.nunique() < 2:
            return False

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.3, stratify=y, random_state=42
        )

        self.scaler.fit(X_train)
        X_train = self.scaler.transform(X_train)
        X_test = self.scaler.transform(X_test)

        self.model = RandomForestClassifier(
            n_estimators=300,
            max_depth=15,
            class_weight='balanced',
            random_state=42,
            n_jobs=-1
        )

        self.model.fit(X_train, y_train)

        y_pred = self.model.predict(X_test)

        self.accuracy = accuracy_score(y_test, y_pred)

        self.model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'features': features,
            'accuracy': self.accuracy,
            'fecha_entrenamiento': datetime.now().isoformat(),
            'total_muestras': len(X)
        }

        with open(self.model_path, 'wb') as f:
            pickle.dump(self.model_data, f)

        return True

    # =======================
    # PREDICCIÓN POR EQUIPO
    # =======================
    def _preparar_datos_equipo(self, equipo):
        fallas = Falla.objects.filter(equipo=equipo)
        num_fallas = fallas.count()

        ultima_falla = fallas.order_by('-fecha_falla').first()
        dias_ultima_falla = (
            (datetime.now() - ultima_falla.fecha_falla).days
            if ultima_falla else 0
        )

        return [
            (datetime.now().date() - equipo.fecha_instalacion).days,
            equipo.potencia_kw,
            equipo.voltaje,
            equipo.horas_operacion,
            num_fallas,
            sum(f.tiempo_parada_horas for f in fallas),
            sum(f.costo_reparacion for f in fallas),
        ]

    def predecir_equipo(self, equipo):
        if not self.model:
            return {'error': 'Modelo no entrenado'}

        datos = self._preparar_datos_equipo(equipo)
        datos_scaled = self.scaler.transform([datos])
        prob = self.model.predict_proba(datos_scaled)[0][1]

        return {
            'equipo': equipo.codigo,
            'probabilidad_falla': round(float(prob), 4),
            'riesgo': self._clasificar_riesgo(prob),
            'confianza_modelo': round(self.accuracy, 4)
        }

    def predecir_todos(self):
        equipos = Equipo.objects.filter(estado='operativo')
        return sorted(
            [self.predecir_equipo(e) for e in equipos],
            key=lambda x: x.get('probabilidad_falla', 0),
            reverse=True
        )

    def _clasificar_riesgo(self, p):
        if p >= 0.7: return 'CRÍTICO'
        if p >= 0.4: return 'ALTO'
        if p >= 0.2: return 'MEDIO'
        return 'BAJO'

    def obtener_metricas(self):
        return {
            'entrenado': self.model is not None,
            'accuracy': round(self.accuracy, 4),
            'fecha_entrenamiento': self.model_data.get('fecha_entrenamiento')
        }
