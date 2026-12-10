# GradBridge — Your Student Bridge to the Career World

GradBridge is a full-stack **Django + React + JavaScript + HTML/CSS** web application built to guide university students from academics into thriving careers, ready for deployment on **Render**.

## Key Connected Features

1. **Homepage (`/`)**: Modern presentation of **About Us**, **Mission**, **Vision**, **Core Values**, interactive pillar filter, connected career-bridge overview, and Contact details.
2. **Student Dashboard (`/dashboard/`)**: Interactive React-powered student profile editor (Full Name, Course, Year of Study, Student Email, Personal Email, Career Interests), live profile completion bar, GPA/Certification/CV KPI cards, and a unified personalized career feed.
3. **Academic Tracker (`/academic_tracker/`)**: Interactive React GPA calculator (semester-by-semester breakdown, honours standing, target GPA planner) + professional certification interest selector, tailored certification recommendations, and a pursued/completed certification roadmap.
4. **Warm CV Reviewer (`/CVreviewer/`)**: Encouraging, human-centered CV feedback that works independently **or** synced with your Academic Tracker (celebrating pursued certifications already on your CV, gently nudging missing ones, and linking directly to matched jobs, events, and articles).
5. **Connected Opportunities (`/jobs/`, `/events/`, `/articles/`, `/interest/`)**: Unified filtering across student interests, Academic Tracker certifications, course of study, and CV insights, plus instant React search/category filters and one-click *"Tailor CV for this role"* integration.

## Local Development

```bash
cd uni_path
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

### Rebuilding the React Frontend (Optional — prebuilt bundle is included)

```bash
cd uni_path/frontend
npm install
npm run build
```

This compiles the React JSX components into `studentsphere/static/js/gradbridge-react.js`.

## Deploying on Render

1. Push the `uni_path` directory to GitHub (or connect your repo with Root Directory set to `uni_path`).
2. In Render, choose **New -> Blueprint** (uses `render.yaml`) or create a **Web Service**:
   - **Build Command**: `./build.sh`
   - **Start Command**: `gunicorn uni_path.wsgi:application`
   - **Environment Variables**: `SECRET_KEY`, `DEBUG=False`, and `DATABASE_URL` (auto-linked from Render PostgreSQL).
