---
title: SAS Code Analyzer Backend
emoji: 🔍
colorFrom: blue
colorTo: purple
sdk: docker
pinned: false
license: mit
---

# SAS Code Analyzer - Backend API

**Production-ready FastAPI backend with MongoDB Atlas**

## Features

- ✅ SAS Code Analysis with Google Gemini AI
- ✅ User Authentication (JWT)
- ✅ MongoDB Atlas (Persistent storage)
- ✅ Admin Dashboard
- ✅ Email Notifications
- ✅ Password Reset
- ✅ Auto-approve admin accounts

## Quick Deploy

1. Create Hugging Face Space with Docker SDK
2. Push this repository
3. Set environment variables:
   - `MONGODB_URI` (MongoDB Atlas connection)
   - `GEMINI_API_KEY` (Google AI)
   - `SECRET_KEY` (JWT secret)
   - `ADMIN_EMAIL` (Admin auto-approve)
4. Wait for deployment (3-5 minutes)

## Environment Variables

See `.env.example` for all required variables.

## API Documentation

After deployment, visit: `https://your-space.hf.space/docs`

## Admin Setup

Admin email is auto-approved on registration:
```bash
python setup_admin_mongo.py
```

Or register via web interface with admin email.

## Tech Stack

- **Backend**: FastAPI (Python)
- **Database**: MongoDB Atlas
- **AI**: Google Gemini
- **Auth**: JWT tokens
- **Hosting**: Hugging Face Spaces (Docker)
