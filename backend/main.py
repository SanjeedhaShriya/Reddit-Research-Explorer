from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from reddit import fetch_posts
from ai import analyze_posts
from db import init_db, get_connection
import json

app = FastAPI()

# Allow React frontend to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
async def startup():
    init_db()

# Request model
class AnalyzeRequest(BaseModel):
    subreddit: str
    query: str

@app.get("/")
def root():
    return {"message": "Reddit Research Tool API is running"}

@app.post("/analyze")
async def analyze(request: AnalyzeRequest):
    try:
        # Step 1: Fetch posts from Reddit
        posts = fetch_posts(request.subreddit, request.query)
        
        if not posts:
            raise HTTPException(status_code=404, detail="No posts found for this search")
        
        # Step 2: Save search to database
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO searches (query, subreddit) VALUES (?, ?)",
            (request.query, request.subreddit)
        )
        search_id = cursor.lastrowid
        
        # Step 3: Save posts to database
        for post in posts:
            cursor.execute(
                "INSERT INTO posts (search_id, title, content, score, num_comments, url) VALUES (?, ?, ?, ?, ?, ?)",
                (search_id, post["title"], post["content"], post["score"], post["num_comments"], post["url"])
            )
        
        conn.commit()
        
        # Step 4: Analyze with AI
        analysis = analyze_posts(posts, request.query)
        
        # Step 5: Save report to database
        cursor.execute(
            "INSERT INTO reports (search_id, pain_points, sentiment, feature_requests, full_report) VALUES (?, ?, ?, ?, ?)",
            (
                search_id,
                json.dumps(analysis["pain_points"]),
                json.dumps(analysis["sentiment"]),
                json.dumps(analysis["feature_requests"]),
                analysis["full_report"]
            )
        )
        conn.commit()
        conn.close()
        
        # Step 6: Return everything to frontend
        return {
            "search_id": search_id,
            "posts": posts,
            "analysis": analysis
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/history")
def get_history():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.id, s.query, s.subreddit, s.created_at, 
               r.pain_points, r.sentiment, r.feature_requests, r.full_report
        FROM searches s
        LEFT JOIN reports r ON s.id = r.search_id
        ORDER BY s.created_at DESC
        LIMIT 10
    """)
    rows = cursor.fetchall()
    conn.close()
    return {"history": [dict(row) for row in rows]}