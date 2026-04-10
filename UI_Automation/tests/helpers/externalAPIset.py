import requests
import time
import uuid
import json
from datetime import datetime
from typing import Optional, Tuple, Dict, Any


class ApiReturnsValues:
    """Class to store API response IDs for tracking created entities"""
    candidate_id: Optional[int] = None
    job_id: Optional[int] = None
    job_title: Optional[str] = None
    contact_id: Optional[int] = None
    deal_id: Optional[int] = None


class GenericAPIHelper:
    """Generic API helper for Recruiterflow external APIs."""
    
    # Class-level shared data storage across all instances
    api_data = ApiReturnsValues()

    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "RF-Api-Key": api_key,
            "Content-Type": "application/json"
        }

    def _is_success_response(self, result: Dict[str, Any]) -> bool:
        """Check if API response indicates success"""
        # If there's a RESULT field, check it
        if 'RESULT' in result:
            return result.get('RESULT') == 'SUCCESS'
        # If there's no RESULT field but we have data/id, consider it success
        # (since HTTP status already passed)
        return bool(result.get('id') or result.get('data'))

    def create_entity(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Generic POST request to create an entity."""
        url = f"{self.base_url}{endpoint}"
        try:
            response = requests.post(url, json=payload, headers=self.headers)
            
            # Log the response details before raising for status
            if response.status_code != 200:
                print(f"❌ API Error: {response.status_code} - {response.text}")
                print(f"Request URL: {url}")
                print(f"Request payload: {payload}")
            
            response.raise_for_status()  # This ensures HTTP status is 2xx
            result = response.json()
            print(f"✅ API call to {endpoint} succeeded. Response: {result}")
            return result
        except requests.exceptions.HTTPError as e:
            # Log detailed error information
            print(f"❌ HTTP Error: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Response status: {e.response.status_code}")
                print(f"Response text: {e.response.text}")
            raise

    def update_entity(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Generic PUT request to update an entity."""
        url = f"{self.base_url}{endpoint}"
        response = requests.put(url, json=payload, headers=self.headers)
        response.raise_for_status()
        result = response.json()
        
        # Validate success response
        if self._is_success_response(result):
            print(f"✅ Update operation succeeded for {endpoint}")
            return result
        else:
            error_msg = result.get('message') or result.get('error') or 'Unknown error'
            raise Exception(f"Failed to update entity at {endpoint}: {error_msg}")

    def delete_entity(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Generic DELETE request."""
        url = f"{self.base_url}{endpoint}"
        response = requests.delete(url, json=payload, headers=self.headers)
        response.raise_for_status()
        result = response.json()
        
        # Validate success response
        if self._is_success_response(result):
            print(f"✅ Delete operation succeeded for {endpoint}")
            return result
        else:
            error_msg = result.get('message') or result.get('error') or 'Unknown error'
            raise Exception(f"Failed to delete entity at {endpoint}: {error_msg}")

    # 🔹 Candidate operations
    def create_candidate(self, name_prefix: str = "swagger candidate") -> Tuple[str, Optional[int]]:
        """Create a new candidate via API"""
        unique_id = str(int(time.time()))
        candidate_name = f"{name_prefix} {unique_id}"

        payload = {
            "name": candidate_name
        }

        try:
            result = self.create_entity("/api/external/candidate/add", payload)
            
            # Validate success response
            if self._is_success_response(result):
                candidate_id = result.get("data", {}).get("id")
                self.api_data.candidate_id = candidate_id
                print(f"✅ Candidate created: {candidate_name} (ID: {candidate_id})")
                return candidate_name, candidate_id
            else:
                error_msg = result.get('message') or result.get('error') or 'Unknown error'
                raise Exception(f"Failed to create candidate: {error_msg}")
                
        except Exception as e:
            print(f"❌ API Error during candidate creation: {str(e)}")
            raise

    # 🔹 Job operations
    def create_job(self, title_prefix: str = "API Job") -> Tuple[str, Optional[int]]:
        """Create a new job via API"""
        unique_id = str(int(time.time()))
        job_title = f"{title_prefix} {unique_id}"

        payload = {
            "about_position": "Job Description",
            "client_company_id": 2,
            "created_by": 178199,
            "department_id": 1,
            "employment_type_id": 1,
            "locations": [55],
            "job_type_id": 1,
            "title": job_title
        }

        try:
            result = self.create_entity("/api/external/job/create", payload)
            
            # Validate success response
            if self._is_success_response(result):
                job_id = result.get("id")
                self.api_data.job_id = job_id
                self.api_data.job_title = job_title
                print(f"✅ Job created: {job_title} (ID: {job_id})")
                return job_title, job_id
            else:
                error_msg = result.get('message') or result.get('error') or 'Unknown error'
                raise Exception(f"Failed to create job: {error_msg}")
                
        except Exception as e:
            print(f"❌ API Error during job creation: {str(e)}")
            raise

    # 🔹 Contact operations
    def create_contact(self, first_name_prefix: str = "swagger", last_name: str = "contact") -> bool:
        """Create a new contact via API"""
        unique_id = str(int(time.time()))
        first_name = f"{first_name_prefix}"
        contact_name = f"{first_name} {last_name}"
        
        payload = {
            "first_name": first_name,
            "last_name": last_name,
            "client_company": "test company"
        }
        
        try:
            result = self.create_entity("/api/external/contact/add", payload)
            if self._is_success_response(result):
                contact_id = result.get('data', {}).get('id')
                self.api_data.contact_id = contact_id
                print(f"✅ Contact created via API: {contact_name} (ID: {contact_id})")
                return True
            else:
                error_msg = result.get('message') or result.get('error') or 'Unknown error'
                raise Exception(f"Failed to create contact: {error_msg}")
        except Exception as e:
            print(f"❌ API Error during contact creation: {str(e)}")
            raise

    # 🔹 Deal/Opportunity operations
    def create_deal(self, name_prefix: str = "API Deal") -> Optional[int]:
        """Create a new deal/opportunity via API"""
        unique_id = str(int(time.time()))
        deal_name = f"{name_prefix} {unique_id}"
        
        payload = {
            "name": deal_name,
            "pipeline_id": 1,
            "stage_id": 1,
            "expected_close_date": "2025-04-16",
            "user_id": 178199,
            "client_company": "99089"
        }
        
        try:
            result = self.create_entity("/api/external/deal/create", payload)
            
            # Validate success response
            if self._is_success_response(result):
                # Extract the ID from the API response
                deal_id = (result.get('data', {}).get('id') or 
                         result.get('id') or 
                         result.get('deal_id') or
                         result.get('result', {}).get('id'))
                         
                self.api_data.deal_id = deal_id
                print(f"✅ Deal created via API: {deal_name} (ID: {deal_id})")
                return deal_id
            else:
                error_msg = result.get('message') or result.get('error') or 'Unknown error'
                raise Exception(f"Failed to create deal: {error_msg}")
            
        except Exception as e:
            print(f"❌ API Error during deal creation: {str(e)}")
            raise

    def move_deal_to_stage(self, deal_id: int, user_id: int, stage_id: int, stage_name: str,
                      close_date: str , expected_close_date: str ,
                      won_reason: list = None, lost_reason: list = None) -> bool:
            payload = {
                "id": deal_id,
                "user_id": user_id,
                "close_date": close_date,
                "expected_close_date": expected_close_date or close_date,
                
                "to_stage": {
                    "id": stage_id,
                    "name": stage_name
                }
            }

            if won_reason:
                payload["won_reason"] = won_reason
            if lost_reason:
                payload["lost_reason"] = lost_reason

            result = None  # Initialize result to avoid UnboundLocalError
            try:
                result = self.create_entity("/api/external/deal/move-stage", payload)
                print(f"🔧 DEBUG: move-stage API response: {result}")
                assert result.get('RESULT') == 'SUCCESS', "Failed to move deal to stage"
                return True
            except Exception as e:
                print(f"❌ API Error moving deal to stage: {str(e)}")
                if result:
                    print(f"🔧 DEBUG: API response was: {result}")
                return False


    def add_candidate_to_job(self, candidate_data, job_data) -> bool:
        """Add a candidate to job pipeline
        
        Args:
            candidate_data: Either candidate_id (int) or tuple (name, candidate_id)
            job_data: Either job_id (int) or tuple (title, job_id)
        """
        # Extract candidate ID from tuple or use directly if it's an int
        if isinstance(candidate_data, tuple):
            candidate_id = candidate_data[1]
        else:
            candidate_id = candidate_data
            
        # Extract job ID from tuple or use directly if it's an int  
        if isinstance(job_data, tuple):
            job_id = job_data[1]
        else:
            job_id = job_data

        payload = {
            "id": candidate_id,
            "job_id": job_id
        }
        
        
        try:
            result = self.create_entity("/api/external/candidate/add-to-job", payload)
            if self._is_success_response(result):
                print(f"✅ Candidate {candidate_id} added to job {job_id} pipeline")
                return True
            else:
                error_msg = result.get('message') or result.get('error') or 'Unknown error'
                raise Exception(f"Failed to add candidate to job pipeline: {error_msg}")
        except Exception as e:
            print(f"❌ API Error adding candidate to job pipeline: {str(e)}")
            raise

    def update_job_stage(self, candidate_id: int, job_id: int, job_stage: str) -> bool:
        """Update a candidate's job stage"""
        payload = {
            "id": candidate_id,
            "job_id": job_id,
            "stage": {
                "name": job_stage
            },
            "user_id": 178199
        }
        
        try:
            result = self.create_entity("/api/external/candidate/move-to-stage", payload)
            if self._is_success_response(result):
                print(f"✅ Job stage updated via API: {job_stage}")
                return True
            else:
                error_msg = result.get('message') or result.get('error') or 'Unknown error'
                raise Exception(f"Failed to update job stage: {error_msg}")
        except Exception as e:
            print(f"❌ API Error updating job stage: {str(e)}")
            raise

    def disqualify_candidate(self, candidate_id: int, job_id: int) -> bool:
        """Disqualify a candidate from a job"""
        payload = {
            "id": candidate_id,
            "job_id": job_id,
            "reason": "Not a good fit",
            "user_id": 178199
        }
        
        try:
            result = self.create_entity("/api/external/candidate/disqualify", payload)
            if self._is_success_response(result):
                print(f"✅ Candidate {candidate_id} disqualified from job {job_id}")
                return True
            else:
                error_msg = result.get('message') or result.get('error') or 'Unknown error'
                raise Exception(f"Failed to disqualify candidate: {error_msg}")
        except Exception as e:
            print(f"❌ API Error disqualifying candidate: {str(e)}")
            raise
    def create_placement(self, user_id: int, job_id: int, candidate_id: int,
                     engagement_type: str, revenue: int, extra_fields: dict = None):
        """
        Generic placement creator for all engagement types:
        - contingent
        - contract
        - retained
        - temporary
        """

        base_payload = {
            "user_id": user_id,
            "placements": [
                {
                    "job": {"id": job_id},
                    "prospect": {"id": candidate_id},
                    "track_revenue": 1
                }
            ]
        }

        placement = base_payload["placements"][0]

        today = datetime.today().strftime("%Y-%m-%d")

        # Engagement-type-specific fields
        if engagement_type == "contingent":
            placement.update({
                "billing_date": today,
                "revenue": {"currency": "USD", "number": revenue},
                "salary": {"currency": "USD", "number": 5000},
                "job_start_date": today
            })

        elif engagement_type == "contract":
            placement.update({
                "contract_start_date": today,
                "contract_end_date": today,
                "pay_rate": {
                    "currency": "USD",
                    "number": 100,
                    "frequency": {"name": "hour"}
                },
                "bill_rate": {
                    "currency": "USD",
                    "number": 150,
                    "frequency": {"name": "hour"}
                },
                "work_quantum": {
                    "number": 8,
                    "unit": {"name": "hour"},
                    "frequency": {"name": "day"},
                    "is_full_time": True
                }
            })

        elif engagement_type == "retained":
            placement.update({
                "billing_date": today,
                "salary": {"currency": "USD", "number": 60000},
                "success_fee": {"currency": "USD", "number": 10000},
                "retainer": {
                    "currency": "USD",
                    "number": 5000,
                    "frequency": {"name": "month"}
                },
                "job_start_date": today
            })

        elif engagement_type == "temporary":
            placement.update({
                "job_start_date": today,
                "pay_rate": {
                    "currency": "USD",
                    "number": 50,
                    "frequency": {"name": "hour"}
                },
                "bill_rate": {
                    "currency": "USD",
                    "number": 75,
                    "frequency": {"name": "hour"}
                },
                "work_quantum": {
                    "number": 1,
                    "unit": {"name": "hour"},
                    "frequency": {"name": "day"},
                    "is_full_time": False
                }
            })
        else:
            raise ValueError(f"Unsupported engagement type: {engagement_type}")

        # Allow test-specific overrides
        if extra_fields:
            placement.update(extra_fields)

        print(f" Creating {engagement_type} placement with payload:\n{json.dumps(base_payload, indent=2)}")

        # FIX: Use correct endpoint and method
        return self.create_entity("/api/external/placement-record/create", base_payload)

    def test_create_contingent_placement(self, candidate_data, job_data, revenue: int):
        """Create a contingent placement for testing"""
        # Extract candidate ID from tuple or use directly if it's an int
        if isinstance(candidate_data, tuple):
            candidate_id = candidate_data[1]
        else:
            candidate_id = candidate_data
            
        # Extract job ID from tuple or use directly if it's an int  
        if isinstance(job_data, tuple):
            job_id = job_data[1]
        else:
            job_id = job_data

        response = self.create_placement(
            user_id=178199,
            job_id=job_id,
            candidate_id=candidate_id,
            engagement_type="contingent",
            revenue=revenue
        )

        # FIX: Check for placement_id instead of RESULT == "SUCCESS"
        if response.get("placement_id"):
            print("✅ Contingent placement created:", response)
            return response
        else:
            error_msg = response.get('message') or response.get('error') or 'Unknown error'
            raise Exception(f"Failed to create contingent placement: {error_msg}")
    
    def validate_post_api_status(
        driver,
        api_partial_url,
        expected_status=200,
        timeout=10
    ):
        """
        Validates the HTTP status code of a POST API call from Network tab.
        Note: Network.enable() should be called BEFORE the action that triggers the API.

        :param driver: Selenium WebDriver instance
        :param api_partial_url: Partial API URL to match (e.g. '/api/events')
        :param expected_status: Expected HTTP status code (default: 200)
        :param timeout: Max time to wait for API call (seconds)
        :return: True if POST API call with expected status is found
        :raises AssertionError: If expected status not received within timeout
        """
        import logging
        logger = logging.getLogger(__name__)

        start_time = time.time()
        checked_request_ids = set()
        request_methods = {}  # Store request methods by request ID

        while time.time() - start_time < timeout:
            logs = driver.get_log("performance")

            for entry in logs:
                try:
                    message = json.loads(entry["message"])["message"]
                    
                    # Track request methods from requestWillBeSent events
                    if message["method"] == "Network.requestWillBeSent":
                        request_id = message["params"]["requestId"]
                        request = message["params"]["request"]
                        request_methods[request_id] = request.get("method", "")
                        
                        # Debug: print all requests with matching URL
                        if api_partial_url in request.get("url", ""):
                            print(f"📡 Found request: {request.get('method')} {request['url']}")
                    
                    # Check if it's a response received event
                    elif message["method"] == "Network.responseReceived":
                        response = message["params"]["response"]
                        request_id = message["params"]["requestId"]

                        # Skip if we've already checked this request
                        if request_id in checked_request_ids:
                            continue
                        
                        checked_request_ids.add(request_id)
                        
                        # Get the HTTP method from our tracked requests
                        http_method = request_methods.get(request_id, "")

                        # Debug: print response for matching URL
                        if api_partial_url in response["url"]:
                            print(f"📥 Response received: {http_method} {response['url']} - Status: {response['status']}")

                        # Verify it's a POST request and matches URL and status
                        if (
                            api_partial_url in response["url"]
                            and http_method == "POST"
                            and response["status"] == expected_status
                        ):
                            print(
                                f"✅ POST API matched: {response['url']} "
                                f"with status {response['status']}"
                            )
                            return True
                
                except (KeyError, json.JSONDecodeError) as e:
                    # Skip malformed log entries
                    logger.debug(f"Skipping malformed log entry: {e}")
                    continue

            time.sleep(0.5)

        # Timeout reached without finding the expected API call
        raise AssertionError(
            f"❌ Expected POST API with status {expected_status} not received "
            f"for URL containing '{api_partial_url}' within {timeout}s timeout"
        )