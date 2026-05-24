import os
from flask import Flask, render_template, request, jsonify, session
from dotenv import load_dotenv

load_dotenv()

import resume_builder
import resume_bank
import drive_uploader

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-in-prod")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/build", methods=["POST"])
def build():
    jd_text = request.form.get("jd_text", "").strip()
    jd_url = request.form.get("jd_url", "").strip()

    if not jd_text and not jd_url:
        return jsonify({"error": "Provide a job description or URL"}), 400

    if jd_url and not jd_text:
        try:
            jd_text = resume_builder.fetch_jd_from_url(jd_url)
        except Exception as e:
            return jsonify({"error": f"Could not fetch URL: {e}"}), 400

    try:
        jd_metadata = resume_builder.analyze_jd(jd_text)
    except Exception as e:
        return jsonify({"error": f"Analysis failed: {e}"}), 500

    base_html = resume_bank.search_bank(
        skills=jd_metadata.get("skills", []),
        title=jd_metadata.get("title", ""),
    )

    try:
        tailored_html = resume_builder.build_resume(jd_text, jd_metadata, base_html)
    except Exception as e:
        return jsonify({"error": f"Resume generation failed: {e}"}), 500

    session["jd_text"] = jd_text
    session["jd_metadata"] = jd_metadata
    session["tailored_html"] = tailored_html

    return render_template(
        "review.html",
        resume_html=tailored_html,
        metadata=jd_metadata,
    )


@app.route("/save", methods=["POST"])
def save():
    html = request.form.get("resume_html", "").strip()
    jd_text = session.get("jd_text", "")
    jd_metadata = session.get("jd_metadata", {})

    if not html:
        return jsonify({"error": "No resume HTML provided"}), 400

    try:
        resume_id = resume_bank.save_resume(html, {
            "title": jd_metadata.get("title", ""),
            "company": jd_metadata.get("company", ""),
            "skills": jd_metadata.get("skills", []),
            "seniority": jd_metadata.get("seniority", ""),
        })
        job_id = resume_bank.save_job(jd_text, jd_metadata)
        resume_bank.save_application(job_id, resume_id)
    except Exception as e:
        return jsonify({"error": f"Save failed: {e}"}), 500

    return jsonify({"success": True, "resume_id": resume_id})


@app.route("/save-to-drive", methods=["POST"])
def save_to_drive():
    html = request.form.get("resume_html", "").strip()
    jd_metadata = session.get("jd_metadata", {})

    if not html:
        return jsonify({"error": "No resume HTML provided"}), 400

    full_html = render_template(
        "resume_template.html",
        resume_html=html,
        metadata=jd_metadata,
        print_mode=True,
    )

    try:
        url = drive_uploader.upload_resume(
            full_html,
            title=jd_metadata.get("title", "Resume"),
            company=jd_metadata.get("company", ""),
        )
    except Exception as e:
        return jsonify({"error": f"Drive upload failed: {e}"}), 500

    return jsonify({"success": True, "url": url})


if __name__ == "__main__":
    app.run(debug=True)
