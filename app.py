import pandas as pd
from flask import Flask, render_template, request
import joblib
import logging
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)

# Load model
model = joblib.load("model/bank_churn_pipeline.pkl")


# =====================================================
# EXPECTED COLUMNS (MODEL INPUT)
# =====================================================
EXPECTED_COLS = [
    "credit_score", "country", "gender", "age", "tenure",
    "balance", "products_number", "credit_card",
    "active_member", "estimated_salary"
]


# =====================================================
# HOME ROUTE
# =====================================================
@app.route("/", methods=["GET", "POST"])
def home():

    prediction = None
    probability = None
    risk_level = None
    recommendations = []
    feature_plot = None

    if request.method == "POST":
        try:
            input_data = {
                "credit_score": float(request.form["credit_score"]),
                "country": request.form["country"],
                "gender": request.form["gender"],
                "age": float(request.form["age"]),
                "tenure": float(request.form["tenure"]),
                "balance": float(request.form["balance"]),
                "products_number": float(request.form["products_number"]),
                "credit_card": int(request.form["credit_card"]),
                "active_member": int(request.form["active_member"]),
                "estimated_salary": float(request.form["estimated_salary"]),
            }

            input_df = pd.DataFrame([input_data])[EXPECTED_COLS]

            result = model.predict(input_df)[0]
            prob = model.predict_proba(input_df)[0][1]
            probability = round(prob * 100, 2)

            if probability < 40:
                risk_level = "Low"
            elif probability < 70:
                risk_level = "Medium"
            else:
                risk_level = "High"

            prediction = "Customer Will Churn" if result == 1 else "Customer Will Not Churn"

            # Recommendations
            if risk_level == "High":
                recommendations.append("Immediate customer call.")
                recommendations.append("Offer retention discount.")

            if input_data["balance"] < 50000:
                recommendations.append("Offer savings upgrade.")

            if input_data["active_member"] == 0:
                recommendations.append("Send engagement email.")

            if input_data["credit_card"] == 0:
                recommendations.append("Offer free credit card.")

            if input_data["products_number"] < 2:
                recommendations.append("Recommend more products.")

            if not recommendations:
                recommendations.append("Maintain normal engagement.")

            # Feature importance
            classifier = model.named_steps["model"]
            preprocessor = model.named_steps["preprocessor"]

            feature_names = preprocessor.get_feature_names_out()
            importances = classifier.feature_importances_

            importance_df = pd.DataFrame({
                "Feature": feature_names,
                "Importance": importances
            }).sort_values(by="Importance", ascending=False).head(10)

            plt.figure()
            plt.barh(importance_df["Feature"], importance_df["Importance"])
            plt.gca().invert_yaxis()

            if not os.path.exists("static"):
                os.makedirs("static")

            plt.savefig("static/feature_importance.png", bbox_inches="tight")
            plt.close()

            feature_plot = "feature_importance.png"

        except Exception as e:
            logging.error(str(e))
            prediction = "Invalid Input"

    return render_template(
        "index.html",
        prediction=prediction,
        probability=probability,
        risk_level=risk_level,
        recommendations=recommendations,
        feature_plot=feature_plot
    )


# =====================================================
# DASHBOARD ROUTE (FIXED)
# =====================================================
@app.route("/dashboard")
def dashboard():

    try:
        data = pd.read_csv("templates/Churn.csv")
        data.columns = data.columns.str.strip()

        # Drop unnecessary
        data = data.drop(columns=["customer_id"], errors="ignore")

        # ==========================
        # CONVERT ENCODED → RAW
        # ==========================
        if "country" not in data.columns:
            def get_country(row):
                if row.get("country_France", 0) == 1:
                    return "France"
                elif row.get("country_Germany", 0) == 1:
                    return "Germany"
                elif row.get("country_Spain", 0) == 1:
                    return "Spain"
                return "France"

            data["country"] = data.apply(get_country, axis=1)

        if "gender" not in data.columns:
            def get_gender(row):
                if row.get("gender_Male", 0) == 1:
                    return "Male"
                elif row.get("gender_Female", 0) == 1:
                    return "Female"
                return "Male"

            data["gender"] = data.apply(get_gender, axis=1)

        # ==========================
        # MODEL INPUT
        # ==========================
        X = data[EXPECTED_COLS]

        predictions = model.predict(X)
        probabilities = model.predict_proba(X)[:, 1]

        data["Predicted_Churn"] = predictions
        data["Churn_Probability"] = probabilities

        # Metrics
        total_customers = len(data)
        predicted_churn = int(data["Predicted_Churn"].sum())
        churn_rate = round((predicted_churn / total_customers) * 100, 2)
        avg_probability = round(data["Churn_Probability"].mean() * 100, 2)

        # Pie chart
        plt.figure()
        data["Predicted_Churn"].value_counts().plot.pie(autopct="%1.1f%%")
        plt.ylabel("")

        if not os.path.exists("static"):
            os.makedirs("static")

        plt.savefig("static/churn_pie.png", bbox_inches="tight")
        plt.close()

        # ==========================
        # TOP 5 (FIXED DISPLAY)
        # ==========================
        high_risk = data.sort_values(
            by="Churn_Probability",
            ascending=False
        ).head(5).copy()

        # Unscale values for display
        high_risk["credit_score"] = (high_risk["credit_score"] * 100 + 650).astype(int)
        high_risk["age"] = (high_risk["age"] * 12 + 40).astype(int)
        high_risk["balance"] = (high_risk["balance"] * 60000 + 100000).astype(int)

        # Risk label
        def get_risk(p):
            if p < 0.4:
                return "Low"
            elif p < 0.7:
                return "Medium"
            else:
                return "High"

        high_risk["Risk"] = high_risk["Churn_Probability"].apply(get_risk)

        # Convert probability to %
        high_risk["Churn_Probability"] = (high_risk["Churn_Probability"] * 100).round(2)

        return render_template(
            "dashboard.html",
            total_customers=total_customers,
            predicted_churn=predicted_churn,
            churn_rate=churn_rate,
            avg_probability=avg_probability,
            high_risk=high_risk.to_dict(orient="records"),
            pie_chart="churn_pie.png"
        )

    except Exception as e:
        logging.error(str(e))
        return f"Dashboard Error: {str(e)}"


# =====================================================
# RUN
# =====================================================
if __name__ == "__main__":
    app.run(debug=True)