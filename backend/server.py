from fastapi import FastAPI, APIRouter, HTTPException, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
import re

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Helper functions for MongoDB serialization
def prepare_for_mongo(data):
    """Convert Python objects to MongoDB-compatible format"""
    if isinstance(data, dict):
        return {k: prepare_for_mongo(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [prepare_for_mongo(item) for item in data]
    elif isinstance(data, datetime):
        return data.isoformat()
    return data

def parse_from_mongo(item):
    """Parse MongoDB documents back to Python objects"""
    if isinstance(item, dict):
        return {k: parse_from_mongo(v) for k, v in item.items()}
    elif isinstance(item, list):
        return [parse_from_mongo(i) for i in item]
    elif isinstance(item, str):
        try:
            return datetime.fromisoformat(item)
        except ValueError:
            return item
    return item

# Data Models
class Skill(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    level: str  # "entry", "mid", "advanced"
    description: Optional[str] = None

class LearningResource(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    provider: str
    provider_logo: Optional[str] = None
    url: str
    type: str  # "course", "tutorial", "book", "certification"
    duration: Optional[str] = None
    cost: Optional[str] = None

class ActionStep(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    duration: str
    order: int
    completed: bool = False

class Career(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    short_description: str
    full_description: str
    skills: Dict[str, List[Skill]]  # {"entry": [...], "mid": [...], "advanced": [...]}
    learning_resources: List[LearningResource]
    action_steps: List[ActionStep]
    salary_range: Optional[str] = None
    growth_outlook: Optional[str] = None
    keywords: List[str]  # For search functionality
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CareerSummary(BaseModel):
    id: str
    title: str
    short_description: str
    top_skills: List[Skill]
    salary_range: Optional[str] = None

class UserPlan(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    career_id: str
    career_title: str
    saved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserPlanCreate(BaseModel):
    session_id: str
    career_id: str

class Feedback(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    career_id: str
    session_id: str
    rating: str  # "positive" or "negative"
    comment: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class FeedbackCreate(BaseModel):
    career_id: str
    session_id: str
    rating: str
    comment: Optional[str] = None

# Initialize sample data
async def init_sample_data():
    """Initialize the database with sample career data"""
    
    # Check if data already exists
    existing_careers = await db.careers.count_documents({})
    if existing_careers > 0:
        return
    
    # Sample careers data
    sample_careers = [
        {
            "title": "Data Analyst",
            "short_description": "Analyze data to help businesses make informed decisions",
            "full_description": "Data analysts collect, process, and analyze large datasets to identify trends, patterns, and insights that help organizations make data-driven decisions. They work with various tools and technologies to transform raw data into actionable business intelligence.",
            "skills": {
                "entry": [
                    {"name": "Excel", "level": "entry", "description": "Spreadsheet analysis and basic formulas"},
                    {"name": "SQL Basics", "level": "entry", "description": "Basic database queries"},
                    {"name": "Statistics", "level": "entry", "description": "Fundamental statistical concepts"}
                ],
                "mid": [
                    {"name": "Python", "level": "mid", "description": "Data manipulation with pandas and numpy"},
                    {"name": "Tableau", "level": "mid", "description": "Data visualization and dashboards"},
                    {"name": "Advanced SQL", "level": "mid", "description": "Complex queries and database optimization"}
                ],
                "advanced": [
                    {"name": "Machine Learning", "level": "advanced", "description": "Predictive modeling and algorithms"},
                    {"name": "Big Data Tools", "level": "advanced", "description": "Hadoop, Spark, and distributed computing"},
                    {"name": "Statistical Modeling", "level": "advanced", "description": "Advanced statistical techniques"}
                ]
            },
            "learning_resources": [
                {
                    "title": "Python for Data Analysis",
                    "provider": "Coursera",
                    "provider_logo": "https://logos-world.net/wp-content/uploads/2021/11/Coursera-Logo.png",
                    "url": "https://coursera.org/learn/python-data-analysis",
                    "type": "course",
                    "duration": "6 weeks",
                    "cost": "$49/month"
                },
                {
                    "title": "SQL for Data Science",
                    "provider": "Codecademy",
                    "provider_logo": "https://static-assets.codecademy.com/assets/favicon/codecademy_favicon.ico",
                    "url": "https://codecademy.com/learn/sql",
                    "type": "course",
                    "duration": "4 weeks",
                    "cost": "$39/month"
                }
            ],
            "action_steps": [
                {
                    "title": "Learn Excel Fundamentals",
                    "description": "Master basic Excel functions, pivot tables, and data analysis tools",
                    "duration": "2 weeks",
                    "order": 1
                },
                {
                    "title": "SQL Basics Course",
                    "description": "Learn to query databases and understand relational data structures",
                    "duration": "4 weeks",
                    "order": 2
                },
                {
                    "title": "Statistics Foundation",
                    "description": "Understand descriptive and inferential statistics",
                    "duration": "3 weeks",
                    "order": 3
                }
            ],
            "salary_range": "$55,000 - $85,000",
            "growth_outlook": "22% growth expected",
            "keywords": ["data", "analyst", "statistics", "excel", "sql", "python", "analytics", "business intelligence"]
        },
        {
            "title": "Software Engineer",
            "short_description": "Design and develop software applications and systems",
            "full_description": "Software engineers design, develop, test, and maintain software applications and systems. They work with various programming languages, frameworks, and tools to create solutions that meet user needs and business requirements.",
            "skills": {
                "entry": [
                    {"name": "Programming Basics", "level": "entry", "description": "Understanding of programming concepts"},
                    {"name": "HTML/CSS", "level": "entry", "description": "Web markup and styling"},
                    {"name": "Git", "level": "entry", "description": "Version control basics"}
                ],
                "mid": [
                    {"name": "JavaScript", "level": "mid", "description": "Modern JS and frameworks"},
                    {"name": "React", "level": "mid", "description": "Frontend framework development"},
                    {"name": "APIs", "level": "mid", "description": "RESTful API design and integration"}
                ],
                "advanced": [
                    {"name": "System Design", "level": "advanced", "description": "Scalable architecture design"},
                    {"name": "DevOps", "level": "advanced", "description": "CI/CD and deployment strategies"},
                    {"name": "Microservices", "level": "advanced", "description": "Distributed system architecture"}
                ]
            },
            "learning_resources": [
                {
                    "title": "Full Stack Web Development",
                    "provider": "freeCodeCamp",
                    "provider_logo": "https://design-style-guide.freecodecamp.org/img/fcc_primary_small.svg",
                    "url": "https://freecodecamp.org/learn",
                    "type": "course",
                    "duration": "300 hours",
                    "cost": "Free"
                }
            ],
            "action_steps": [
                {
                    "title": "Choose Programming Language",
                    "description": "Select and learn your first programming language (Python, JavaScript, or Java recommended)",
                    "duration": "6 weeks",
                    "order": 1
                }
            ],
            "salary_range": "$70,000 - $130,000",
            "growth_outlook": "25% growth expected",
            "keywords": ["software", "engineer", "programming", "coding", "developer", "javascript", "python", "java", "web development"]
        },
        {
            "title": "Digital Marketing Manager",
            "short_description": "Plan and execute digital marketing campaigns across multiple channels",
            "full_description": "Digital marketing managers develop and implement comprehensive digital marketing strategies to promote products, services, or brands online. They manage campaigns across various digital channels including social media, email, search engines, and websites.",
            "skills": {
                "entry": [
                    {"name": "Social Media", "level": "entry", "description": "Understanding of major social platforms"},
                    {"name": "Content Writing", "level": "entry", "description": "Creating engaging written content"},
                    {"name": "Basic Analytics", "level": "entry", "description": "Understanding web analytics basics"}
                ],
                "mid": [
                    {"name": "Google Ads", "level": "mid", "description": "PPC campaign management"},
                    {"name": "SEO/SEM", "level": "mid", "description": "Search engine optimization and marketing"},
                    {"name": "Email Marketing", "level": "mid", "description": "Email campaign strategy and automation"}
                ],
                "advanced": [
                    {"name": "Marketing Automation", "level": "advanced", "description": "Advanced automation tools and workflows"},
                    {"name": "Data Analysis", "level": "advanced", "description": "Marketing data analysis and insights"},
                    {"name": "Strategic Planning", "level": "advanced", "description": "Long-term marketing strategy development"}
                ]
            },
            "learning_resources": [
                {
                    "title": "Google Digital Marketing Course",
                    "provider": "Google",
                    "provider_logo": "https://developers.google.com/site-assets/logo-google.svg",
                    "url": "https://skillshop.withgoogle.com",
                    "type": "certification",
                    "duration": "40 hours",
                    "cost": "Free"
                }
            ],
            "action_steps": [
                {
                    "title": "Complete Google Analytics Certification",
                    "description": "Learn to track and analyze website performance",
                    "duration": "2 weeks",
                    "order": 1
                }
            ],
            "salary_range": "$50,000 - $90,000",
            "growth_outlook": "13% growth expected",
            "keywords": ["marketing", "digital", "social media", "advertising", "seo", "campaigns", "analytics", "content"]
        },
        {
            "title": "UX Designer",
            "short_description": "Design user-centered experiences for digital products",
            "full_description": "UX designers research, design, and test user experiences for websites, mobile apps, and other digital products. They focus on understanding user needs and creating intuitive, accessible, and enjoyable interfaces.",
            "skills": {
                "entry": [
                    {"name": "Design Thinking", "level": "entry", "description": "User-centered design methodology"},
                    {"name": "Wireframing", "level": "entry", "description": "Basic layout and structure design"},
                    {"name": "User Research", "level": "entry", "description": "Understanding user needs and behaviors"}
                ],
                "mid": [
                    {"name": "Prototyping", "level": "mid", "description": "Interactive prototype development"},
                    {"name": "Figma/Sketch", "level": "mid", "description": "Professional design tools"},
                    {"name": "Usability Testing", "level": "mid", "description": "Testing and validation methods"}
                ],
                "advanced": [
                    {"name": "Design Systems", "level": "advanced", "description": "Scalable design system creation"},
                    {"name": "Advanced Research", "level": "advanced", "description": "Complex research methodologies"},
                    {"name": "Design Strategy", "level": "advanced", "description": "Strategic design thinking"}
                ]
            },
            "learning_resources": [
                {
                    "title": "UX Design Certificate",
                    "provider": "Google",
                    "provider_logo": "https://developers.google.com/site-assets/logo-google.svg",
                    "url": "https://coursera.org/professional-certificates/google-ux-design",
                    "type": "certification",
                    "duration": "6 months",
                    "cost": "$49/month"
                }
            ],
            "action_steps": [
                {
                    "title": "Learn Design Fundamentals",
                    "description": "Study color theory, typography, and visual hierarchy",
                    "duration": "3 weeks",
                    "order": 1
                }
            ],
            "salary_range": "$60,000 - $110,000",
            "growth_outlook": "18% growth expected",
            "keywords": ["ux", "user experience", "design", "ui", "interface", "usability", "research", "prototyping", "figma"]
        },
        {
            "title": "Cybersecurity Analyst",
            "short_description": "Protect organizations from digital threats and security breaches",
            "full_description": "Cybersecurity analysts monitor, detect, and respond to security threats. They implement security measures, conduct risk assessments, and ensure compliance with security policies and regulations.",
            "skills": {
                "entry": [
                    {"name": "Network Basics", "level": "entry", "description": "Understanding of networking protocols"},
                    {"name": "Operating Systems", "level": "entry", "description": "Windows and Linux fundamentals"},
                    {"name": "Security Fundamentals", "level": "entry", "description": "Basic cybersecurity concepts"}
                ],
                "mid": [
                    {"name": "Incident Response", "level": "mid", "description": "Security incident handling"},
                    {"name": "SIEM Tools", "level": "mid", "description": "Security monitoring platforms"},
                    {"name": "Risk Assessment", "level": "mid", "description": "Security risk evaluation"}
                ],
                "advanced": [
                    {"name": "Penetration Testing", "level": "advanced", "description": "Ethical hacking and testing"},
                    {"name": "Security Architecture", "level": "advanced", "description": "Designing secure systems"},
                    {"name": "Compliance", "level": "advanced", "description": "Regulatory compliance management"}
                ]
            },
            "learning_resources": [
                {
                    "title": "CompTIA Security+",
                    "provider": "CompTIA",
                    "provider_logo": "https://comptiacdn.azureedge.net/webcontent/images/default-source/siteicons/comptia_logo_cmyk.png",
                    "url": "https://comptia.org/certifications/security",
                    "type": "certification",
                    "duration": "3 months",
                    "cost": "$370"
                }
            ],
            "action_steps": [
                {
                    "title": "Study Network Security",
                    "description": "Learn about firewalls, VPNs, and network protocols",
                    "duration": "4 weeks",
                    "order": 1
                }
            ],
            "salary_range": "$65,000 - $120,000",
            "growth_outlook": "35% growth expected",
            "keywords": ["cybersecurity", "security", "analyst", "threats", "network", "protection", "hacking", "compliance"]
        }
    ]
    
    # Add UUIDs and prepare data
    careers_to_insert = []
    for career_data in sample_careers:
        career = Career(**career_data)
        careers_to_insert.append(prepare_for_mongo(career.dict()))
    
    # Insert careers
    await db.careers.insert_many(careers_to_insert)
    print(f"Inserted {len(careers_to_insert)} sample careers")

# API Endpoints
@api_router.get("/")
async def root():
    return {"message": "Career Guidance API"}

@api_router.get("/search", response_model=List[CareerSummary])
async def search_careers(keyword: str = Query(..., description="Search keyword")):
    """Search careers by keyword matching in title, description, or skills"""
    
    # Create case-insensitive regex pattern
    search_pattern = re.compile(keyword, re.IGNORECASE)
    
    # Search in multiple fields
    query = {
        "$or": [
            {"title": {"$regex": search_pattern}},
            {"short_description": {"$regex": search_pattern}},
            {"full_description": {"$regex": search_pattern}},
            {"keywords": {"$in": [search_pattern]}},
            {"skills.entry.name": {"$regex": search_pattern}},
            {"skills.mid.name": {"$regex": search_pattern}},
            {"skills.advanced.name": {"$regex": search_pattern}}
        ]
    }
    
    careers = await db.careers.find(query).limit(20).to_list(20)
    
    # Convert to CareerSummary format
    summaries = []
    for career in careers:
        # Get top 3 skills across all levels
        all_skills = []
        if "skills" in career:
            for level in ["entry", "mid", "advanced"]:
                if level in career["skills"]:
                    all_skills.extend(career["skills"][level])
        
        top_skills = all_skills[:3]  # Take first 3 skills
        
        summary = CareerSummary(
            id=career["id"],
            title=career["title"],
            short_description=career["short_description"],
            top_skills=[Skill(**skill) for skill in top_skills],
            salary_range=career.get("salary_range")
        )
        summaries.append(summary)
    
    return summaries

@api_router.get("/careers", response_model=List[CareerSummary])
async def get_all_careers():
    """Get all available careers as summaries"""
    careers = await db.careers.find().to_list(100)
    
    summaries = []
    for career in careers:
        # Get top 3 skills across all levels
        all_skills = []
        if "skills" in career:
            for level in ["entry", "mid", "advanced"]:
                if level in career["skills"]:
                    all_skills.extend(career["skills"][level])
        
        top_skills = all_skills[:3]
        
        summary = CareerSummary(
            id=career["id"],
            title=career["title"],
            short_description=career["short_description"],
            top_skills=[Skill(**skill) for skill in top_skills],
            salary_range=career.get("salary_range")
        )
        summaries.append(summary)
    
    return summaries

@api_router.get("/careers/{career_id}", response_model=Career)
async def get_career_details(career_id: str):
    """Get detailed information about a specific career"""
    career = await db.careers.find_one({"id": career_id})
    
    if not career:
        raise HTTPException(status_code=404, detail="Career not found")
    
    return Career(**parse_from_mongo(career))

@api_router.post("/user-plans", response_model=UserPlan)
async def save_career_plan(plan_data: UserPlanCreate):
    """Save a career plan to user's dashboard"""
    
    # Check if career exists
    career = await db.careers.find_one({"id": plan_data.career_id})
    if not career:
        raise HTTPException(status_code=404, detail="Career not found")
    
    # Check if already saved
    existing = await db.user_plans.find_one({
        "session_id": plan_data.session_id,
        "career_id": plan_data.career_id
    })
    
    if existing:
        raise HTTPException(status_code=400, detail="Career plan already saved")
    
    # Create new plan
    user_plan = UserPlan(
        session_id=plan_data.session_id,
        career_id=plan_data.career_id,
        career_title=career["title"]
    )
    
    plan_dict = prepare_for_mongo(user_plan.dict())
    await db.user_plans.insert_one(plan_dict)
    
    return user_plan

@api_router.delete("/user-plans/{plan_id}")
async def remove_career_plan(plan_id: str):
    """Remove a saved career plan"""
    result = await db.user_plans.delete_one({"id": plan_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    return {"message": "Plan removed successfully"}

@api_router.get("/user-plans", response_model=List[UserPlan])
async def get_user_plans(session_id: str = Query(..., description="User session ID")):
    """Get all saved career plans for a user"""
    plans = await db.user_plans.find({"session_id": session_id}).to_list(100)
    
    return [UserPlan(**parse_from_mongo(plan)) for plan in plans]

@api_router.post("/feedback", response_model=Feedback)
async def submit_feedback(feedback_data: FeedbackCreate):
    """Submit feedback for a career path"""
    
    # Validate career exists
    career = await db.careers.find_one({"id": feedback_data.career_id})
    if not career:
        raise HTTPException(status_code=404, detail="Career not found")
    
    # Create feedback
    feedback = Feedback(**feedback_data.dict())
    feedback_dict = prepare_for_mongo(feedback.dict())
    await db.feedback.insert_one(feedback_dict)
    
    return feedback

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    """Initialize sample data on startup"""
    await init_sample_data()
    logger.info("Career Guidance API started successfully")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()