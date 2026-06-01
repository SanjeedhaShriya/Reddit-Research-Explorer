from google import genai
from google.genai import types
import os
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def analyze_posts(posts: list, query: str):
    # Prepare the text content from posts
    content = ""
    for i, post in enumerate(posts[:15]):
        content += f"\nPost {i+1}: {post['title']}\n"
        if post['content']:
            content += f"Content: {post['content'][:500]}\n"
        content += f"Upvotes: {post['score']}, Comments: {post['num_comments']}\n"

    prompt = f"""
    You are a market research analyst. Analyze these Reddit posts about "{query}" and provide:

    1. PAIN POINTS: List the top 5 pain points or problems people are experiencing
    2. SENTIMENT: Overall sentiment (positive/negative/mixed) with a brief explanation
    3. FEATURE REQUESTS: Top 5 features or solutions people are asking for
    4. MARKET REPORT: A concise 2-3 paragraph market research summary

    Reddit Posts:
    {content}

    Respond in this exact JSON format:
    {{
        "pain_points": ["point 1", "point 2", "point 3", "point 4", "point 5"],
        "sentiment": {{
            "overall": "positive/negative/mixed",
            "explanation": "brief explanation here"
        }},
        "feature_requests": ["feature 1", "feature 2", "feature 3", "feature 4", "feature 5"],
        "full_report": "paragraph 1...\\n\\nparagraph 2...\\n\\nparagraph 3..."
    }}
    """

    try:
        response = client.models.generate_content(
            model="gemini-1.5-flash",
            contents=prompt
        )
        text = response.text.strip()

        # Clean up markdown formatting if present
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]

        import json
        return json.loads(text.strip())

    except Exception as e:
        print(f"Error analyzing posts: {e}")
        return {
            "pain_points": ["Analysis failed - please try again"],
            "sentiment": {"overall": "unknown", "explanation": str(e)},
            "feature_requests": ["Analysis failed - please try again"],
            "full_report": f"Analysis failed due to an error: {str(e)}"
        }