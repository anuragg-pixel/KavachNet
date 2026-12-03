import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import cross_val_score

from simulator import make_dataset, CLASSES
from features import build_matrix, feature_names


def main():
    train_windows, y_train = make_dataset(per_class=500, seed=1)
    test_windows, y_test = make_dataset(per_class=200, seed=2)
    X_train = build_matrix(train_windows)
    X_test = build_matrix(test_windows)

    model = RandomForestClassifier(n_estimators=200, max_depth=12, random_state=0, n_jobs=-1)
    cv = cross_val_score(model, X_train, y_train, cv=5)
    model.fit(X_train, y_train)

    pred = model.predict(X_test)
    print("cv accuracy: %.3f +/- %.3f" % (cv.mean(), cv.std()))
    print(classification_report(y_test, pred, target_names=CLASSES, digits=3))
    print("confusion matrix (rows true, cols predicted)")
    print(confusion_matrix(y_test, pred))

    order = np.argsort(model.feature_importances_)[::-1][:8]
    names = feature_names()
    print("top features")
    for i in order:
        print("  %-22s %.3f" % (names[i], model.feature_importances_[i]))

    joblib.dump(model, "activity_model.joblib")


if __name__ == "__main__":
    main()
