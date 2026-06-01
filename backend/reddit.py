import requests
import time

HEADERS = {
    "User-Agent": "reddit-research-tool/1.0 (personal project)"
}

import praw

# Initialize PRAW with your credentials
reddit = praw.Reddit(
    client_id="your_client_id",
    client_secret="your_client_secret",
    user_agent="your_user_agent"
)
def fetch_posts(subreddit: str, query: str, limit: int = 25):
    posts = []
    try:
        subreddit_instance = reddit.subreddit(subreddit)
        for submission in subreddit_instance.search(query, limit=limit):
            posts.append({
                "title": submission.title,
                "content": submission.selftext,
                "score": submission.score,
                "num_comments": submission.num_comments,
                "url": submission.url,
            })
    except Exception as e:
        print(f"Error fetching posts: {e}")
    return posts


def fetch_comments(post_url: str, limit: int = 10):
    comments = []
    
    # Convert permalink to JSON endpoint
    json_url = f"https://www.reddit.com{post_url}.json"
    
    try:
        response = requests.get(json_url, headers=HEADERS)
        response.raise_for_status()
        data = response.json()
        
        if len(data) > 1:
            for comment in data[1]["data"]["children"][:limit]:
                c = comment["data"]
                if c.get("body") and c["body"] != "[deleted]":
                    comments.append({
                        "body": c.get("body", ""),
                        "score": c.get("score", 0)
                    })
        
        time.sleep(1)
        
    except requests.exceptions.RequestException as e:
        print(f"Error fetching comments: {e}")
    
    return comments