#!/usr/bin/env python3
"""
Career Guidance API Backend Testing Suite
Tests all backend endpoints with realistic data
"""

import requests
import json
import uuid
from datetime import datetime
import sys

# Get backend URL from environment
BACKEND_URL = "https://career-compass-api.preview.emergentagent.com/api"

class CareerAPITester:
    def __init__(self):
        self.base_url = BACKEND_URL
        self.session_id = f"user_{uuid.uuid4().hex[:8]}"
        self.saved_plan_id = None
        self.career_ids = []
        self.test_results = {
            "passed": 0,
            "failed": 0,
            "errors": []
        }
    
    def log_result(self, test_name, success, message=""):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        if message:
            print(f"   {message}")
        
        if success:
            self.test_results["passed"] += 1
        else:
            self.test_results["failed"] += 1
            self.test_results["errors"].append(f"{test_name}: {message}")
    
    def test_health_check(self):
        """Test GET /api/ - Basic health check"""
        try:
            response = requests.get(f"{self.base_url}/")
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "Career Guidance API" in data["message"]:
                    self.log_result("Health Check", True, f"Response: {data}")
                else:
                    self.log_result("Health Check", False, f"Unexpected response format: {data}")
            else:
                self.log_result("Health Check", False, f"Status: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            self.log_result("Health Check", False, f"Exception: {str(e)}")
    
    def test_get_all_careers(self):
        """Test GET /api/careers - Get all careers list"""
        try:
            response = requests.get(f"{self.base_url}/careers")
            
            if response.status_code == 200:
                careers = response.json()
                if isinstance(careers, list) and len(careers) > 0:
                    # Store career IDs for later tests
                    self.career_ids = [career["id"] for career in careers]
                    
                    # Validate structure of first career
                    first_career = careers[0]
                    required_fields = ["id", "title", "short_description", "top_skills", "salary_range"]
                    
                    missing_fields = [field for field in required_fields if field not in first_career]
                    if not missing_fields:
                        self.log_result("Get All Careers", True, f"Found {len(careers)} careers")
                    else:
                        self.log_result("Get All Careers", False, f"Missing fields: {missing_fields}")
                else:
                    self.log_result("Get All Careers", False, f"Expected list with careers, got: {type(careers)}")
            else:
                self.log_result("Get All Careers", False, f"Status: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            self.log_result("Get All Careers", False, f"Exception: {str(e)}")
    
    def test_search_careers(self):
        """Test GET /api/search?keyword=... - Search careers by keyword"""
        test_keywords = ["data", "python", "marketing"]
        
        for keyword in test_keywords:
            try:
                response = requests.get(f"{self.base_url}/search", params={"keyword": keyword})
                
                if response.status_code == 200:
                    results = response.json()
                    if isinstance(results, list):
                        if len(results) > 0:
                            # Validate that results contain the keyword
                            first_result = results[0]
                            keyword_found = (
                                keyword.lower() in first_result.get("title", "").lower() or
                                keyword.lower() in first_result.get("short_description", "").lower()
                            )
                            
                            if keyword_found:
                                self.log_result(f"Search '{keyword}'", True, f"Found {len(results)} results")
                            else:
                                self.log_result(f"Search '{keyword}'", False, f"Results don't contain keyword '{keyword}'")
                        else:
                            self.log_result(f"Search '{keyword}'", True, f"No results found (valid response)")
                    else:
                        self.log_result(f"Search '{keyword}'", False, f"Expected list, got: {type(results)}")
                else:
                    self.log_result(f"Search '{keyword}'", False, f"Status: {response.status_code}, Response: {response.text}")
                    
            except Exception as e:
                self.log_result(f"Search '{keyword}'", False, f"Exception: {str(e)}")
    
    def test_career_details(self):
        """Test GET /api/careers/{career_id} - Get specific career details"""
        if not self.career_ids:
            self.log_result("Career Details", False, "No career IDs available from previous tests")
            return
        
        # Test with first career ID
        career_id = self.career_ids[0]
        
        try:
            response = requests.get(f"{self.base_url}/careers/{career_id}")
            
            if response.status_code == 200:
                career = response.json()
                
                # Validate detailed career structure
                required_fields = [
                    "id", "title", "short_description", "full_description", 
                    "skills", "learning_resources", "action_steps", 
                    "salary_range", "growth_outlook", "keywords"
                ]
                
                missing_fields = [field for field in required_fields if field not in career]
                if not missing_fields:
                    # Validate skills structure
                    skills = career.get("skills", {})
                    if all(level in skills for level in ["entry", "mid", "advanced"]):
                        self.log_result("Career Details", True, f"Career '{career['title']}' has complete structure")
                    else:
                        self.log_result("Career Details", False, "Skills missing required levels (entry/mid/advanced)")
                else:
                    self.log_result("Career Details", False, f"Missing fields: {missing_fields}")
            else:
                self.log_result("Career Details", False, f"Status: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            self.log_result("Career Details", False, f"Exception: {str(e)}")
        
        # Test with invalid career ID
        try:
            invalid_id = "invalid-career-id"
            response = requests.get(f"{self.base_url}/careers/{invalid_id}")
            
            if response.status_code == 404:
                self.log_result("Career Details (Invalid ID)", True, "Correctly returned 404 for invalid ID")
            else:
                self.log_result("Career Details (Invalid ID)", False, f"Expected 404, got {response.status_code}")
                
        except Exception as e:
            self.log_result("Career Details (Invalid ID)", False, f"Exception: {str(e)}")
    
    def test_save_career_plan(self):
        """Test POST /api/user-plans - Save a career plan"""
        if not self.career_ids:
            self.log_result("Save Career Plan", False, "No career IDs available from previous tests")
            return
        
        career_id = self.career_ids[0]
        plan_data = {
            "session_id": self.session_id,
            "career_id": career_id
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/user-plans",
                json=plan_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                saved_plan = response.json()
                
                required_fields = ["id", "session_id", "career_id", "career_title", "saved_at"]
                missing_fields = [field for field in required_fields if field not in saved_plan]
                
                if not missing_fields:
                    self.saved_plan_id = saved_plan["id"]
                    self.log_result("Save Career Plan", True, f"Saved plan for career: {saved_plan['career_title']}")
                else:
                    self.log_result("Save Career Plan", False, f"Missing fields in response: {missing_fields}")
            else:
                self.log_result("Save Career Plan", False, f"Status: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            self.log_result("Save Career Plan", False, f"Exception: {str(e)}")
        
        # Test duplicate save (should fail)
        try:
            response = requests.post(
                f"{self.base_url}/user-plans",
                json=plan_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 400:
                self.log_result("Save Career Plan (Duplicate)", True, "Correctly prevented duplicate save")
            else:
                self.log_result("Save Career Plan (Duplicate)", False, f"Expected 400, got {response.status_code}")
                
        except Exception as e:
            self.log_result("Save Career Plan (Duplicate)", False, f"Exception: {str(e)}")
    
    def test_get_user_plans(self):
        """Test GET /api/user-plans?session_id=... - Get user's saved plans"""
        try:
            response = requests.get(
                f"{self.base_url}/user-plans",
                params={"session_id": self.session_id}
            )
            
            if response.status_code == 200:
                plans = response.json()
                
                if isinstance(plans, list):
                    if len(plans) > 0:
                        # Should have at least the plan we saved
                        first_plan = plans[0]
                        if first_plan.get("session_id") == self.session_id:
                            self.log_result("Get User Plans", True, f"Found {len(plans)} saved plans")
                        else:
                            self.log_result("Get User Plans", False, "Plan session_id doesn't match")
                    else:
                        self.log_result("Get User Plans", False, "No plans found for user (expected at least 1)")
                else:
                    self.log_result("Get User Plans", False, f"Expected list, got: {type(plans)}")
            else:
                self.log_result("Get User Plans", False, f"Status: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            self.log_result("Get User Plans", False, f"Exception: {str(e)}")
    
    def test_remove_career_plan(self):
        """Test DELETE /api/user-plans/{plan_id} - Remove a saved plan"""
        if not self.saved_plan_id:
            self.log_result("Remove Career Plan", False, "No saved plan ID available from previous tests")
            return
        
        try:
            response = requests.delete(f"{self.base_url}/user-plans/{self.saved_plan_id}")
            
            if response.status_code == 200:
                result = response.json()
                if "message" in result and "removed" in result["message"].lower():
                    self.log_result("Remove Career Plan", True, f"Plan removed: {result['message']}")
                else:
                    self.log_result("Remove Career Plan", False, f"Unexpected response: {result}")
            else:
                self.log_result("Remove Career Plan", False, f"Status: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            self.log_result("Remove Career Plan", False, f"Exception: {str(e)}")
        
        # Test removing non-existent plan
        try:
            invalid_id = "invalid-plan-id"
            response = requests.delete(f"{self.base_url}/user-plans/{invalid_id}")
            
            if response.status_code == 404:
                self.log_result("Remove Career Plan (Invalid ID)", True, "Correctly returned 404 for invalid plan ID")
            else:
                self.log_result("Remove Career Plan (Invalid ID)", False, f"Expected 404, got {response.status_code}")
                
        except Exception as e:
            self.log_result("Remove Career Plan (Invalid ID)", False, f"Exception: {str(e)}")
    
    def test_submit_feedback(self):
        """Test POST /api/feedback - Submit feedback"""
        if not self.career_ids:
            self.log_result("Submit Feedback", False, "No career IDs available from previous tests")
            return
        
        feedback_data = {
            "career_id": self.career_ids[0],
            "session_id": self.session_id,
            "rating": "positive",
            "comment": "This career path looks very promising and well-structured!"
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/feedback",
                json=feedback_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                feedback = response.json()
                
                required_fields = ["id", "career_id", "session_id", "rating", "comment", "created_at"]
                missing_fields = [field for field in required_fields if field not in feedback]
                
                if not missing_fields:
                    self.log_result("Submit Feedback", True, f"Feedback submitted with rating: {feedback['rating']}")
                else:
                    self.log_result("Submit Feedback", False, f"Missing fields in response: {missing_fields}")
            else:
                self.log_result("Submit Feedback", False, f"Status: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            self.log_result("Submit Feedback", False, f"Exception: {str(e)}")
        
        # Test feedback with negative rating
        negative_feedback = {
            "career_id": self.career_ids[0],
            "session_id": self.session_id,
            "rating": "negative",
            "comment": "Not enough detail in the learning resources section."
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/feedback",
                json=negative_feedback,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                self.log_result("Submit Feedback (Negative)", True, "Negative feedback submitted successfully")
            else:
                self.log_result("Submit Feedback (Negative)", False, f"Status: {response.status_code}")
                
        except Exception as e:
            self.log_result("Submit Feedback (Negative)", False, f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all API tests in sequence"""
        print("=" * 60)
        print("CAREER GUIDANCE API BACKEND TESTING")
        print("=" * 60)
        print(f"Testing API at: {self.base_url}")
        print(f"Test session ID: {self.session_id}")
        print("-" * 60)
        
        # Run tests in logical order
        self.test_health_check()
        self.test_get_all_careers()
        self.test_search_careers()
        self.test_career_details()
        self.test_save_career_plan()
        self.test_get_user_plans()
        self.test_remove_career_plan()
        self.test_submit_feedback()
        
        # Print summary
        print("-" * 60)
        print("TEST SUMMARY")
        print("-" * 60)
        print(f"✅ Passed: {self.test_results['passed']}")
        print(f"❌ Failed: {self.test_results['failed']}")
        
        if self.test_results['errors']:
            print("\nFAILED TESTS:")
            for error in self.test_results['errors']:
                print(f"  • {error}")
        
        print("-" * 60)
        
        return self.test_results['failed'] == 0

if __name__ == "__main__":
    tester = CareerAPITester()
    success = tester.run_all_tests()
    
    if success:
        print("🎉 ALL TESTS PASSED!")
        sys.exit(0)
    else:
        print("💥 SOME TESTS FAILED!")
        sys.exit(1)