
import dlib
import numpy as np
import face_recognition_models
from sklearn.svm import SVC
import streamlit as st
from src.batabase.db import get_all_students

# pyright: reportAttributeAccessIssue=false
@st.cache_resource
def load_dlib_models():
    detector = dlib.get_frontal_face_detector()

    sp = dlib.shape_predictor(
        face_recognition_models.pose_predictor_model_location()
    )

    facerec = dlib.face_recognition_model_v1(
        face_recognition_models.face_recognition_model_location()
    )

    return detector, sp, facerec


def get_face_embeddings(image_np):
    detector, sp, facerec = load_dlib_models()

    image_np = np.asarray(image_np, dtype=np.uint8)
    faces = detector(image_np, 1)

    encodings = []

    for face in faces:
        shape = sp(image_np, face)

        face_descriptor = facerec.compute_face_descriptor(
            image_np,
            shape
        )

        encoding = np.array(face_descriptor)
        encodings.append(encoding)

    return encodings


@st.cache_resource
def get_trained_model():
    X = []
    Y = []

    student_db = get_all_students()

    for student in student_db:
        if not isinstance(student, dict):
            continue

        embedding = student.get("face_embedding")
        student_id = student.get("student_id")

        if embedding is not None and student_id is not None:
            embedding = np.asarray(embedding, dtype=np.float64)

            if embedding.shape == (128,):
                X.append(embedding)
                Y.append(student_id)

    if len(X) == 0:
        return None

    X = np.array(X)
    Y = np.array(Y)

    clf = None

    if len(np.unique(Y)) >= 2:
        clf = SVC(
            kernel="linear",
            probability=True,
            class_weight="balanced"
        )

        clf.fit(X, Y)

    return {
        "clf": clf,
        "X": X,
        "Y": Y
    }


def train_classifier():
    get_trained_model.clear()

    model_data = get_trained_model()

    return model_data is not None


def predict_attendance(class_image_np):
    encodings = get_face_embeddings(class_image_np)

    detected_student = {}

    model_data = get_trained_model()

    if model_data is None:
        return {}, [], len(encodings)

    clf = model_data["clf"]
    X_train = model_data["X"]
    Y_train = model_data["Y"]

    all_students = sorted(np.unique(Y_train).tolist())

    for encoding in encodings:
        if clf is not None:
            predicted_id = clf.predict([encoding])[0]
        else:
            predicted_id = all_students[0]

        student_indices = np.where(Y_train == predicted_id)[0]

        distances = [
            np.linalg.norm(X_train[i] - encoding)
            for i in student_indices
        ]

        best_match_score = min(distances)

        resemblance_threshold = 0.6

        if best_match_score <= resemblance_threshold:
            detected_student[predicted_id] = True

    return detected_student, all_students, len(encodings)
