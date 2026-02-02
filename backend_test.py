import requests
import sys
import json
from datetime import datetime

class FichaAPITester:
    def __init__(self, base_url="https://private-albums-4.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json() if response.content else {}
                except:
                    response_data = {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json() if response.content else {}
                    print(f"   Error response: {error_data}")
                except:
                    print(f"   Raw response: {response.text}")
                response_data = {}

            self.test_results.append({
                'name': name,
                'method': method,
                'endpoint': endpoint,
                'expected_status': expected_status,
                'actual_status': response.status_code,
                'success': success,
                'response_data': response_data
            })

            return success, response_data

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.test_results.append({
                'name': name,
                'method': method,
                'endpoint': endpoint,
                'expected_status': expected_status,
                'actual_status': 'ERROR',
                'success': False,
                'error': str(e)
            })
            return False, {}

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        success, response = self.run_test(
            "Root API Endpoint",
            "GET",
            "",
            200
        )
        return success

    def test_cloudinary_signature(self):
        """Test Cloudinary signature generation"""
        success, response = self.run_test(
            "Cloudinary Signature Generation",
            "GET",
            "cloudinary/signature",
            200,
            params={"folder": "ficha_uploads"}
        )
        
        if success:
            required_fields = ['signature', 'timestamp', 'cloud_name', 'api_key', 'folder']
            missing_fields = [field for field in required_fields if field not in response]
            if missing_fields:
                print(f"   ⚠️  Missing fields in response: {missing_fields}")
                return False
            else:
                print(f"   ✅ All required fields present: {list(response.keys())}")
        
        return success

    def test_get_images_empty(self):
        """Test getting images when database is empty"""
        success, response = self.run_test(
            "Get Images (Empty Database)",
            "GET",
            "images",
            200
        )
        
        if success:
            if isinstance(response, list):
                print(f"   ✅ Returned list with {len(response)} images")
            else:
                print(f"   ⚠️  Expected list, got {type(response)}")
                return False
        
        return success

    def test_create_image(self):
        """Test creating a new image record"""
        test_image_data = {
            "url": "https://test.example.com/test-image.jpg",
            "public_id": "test/test-image",
            "alt": "Test Image for API Testing"
        }
        
        success, response = self.run_test(
            "Create Image Record",
            "POST",
            "images",
            200,
            data=test_image_data
        )
        
        if success:
            required_fields = ['id', 'url', 'public_id', 'alt', 'created_at']
            missing_fields = [field for field in required_fields if field not in response]
            if missing_fields:
                print(f"   ⚠️  Missing fields in response: {missing_fields}")
                return False, None
            else:
                print(f"   ✅ Image created with ID: {response.get('id')}")
                return True, response.get('id')
        
        return False, None

    def test_get_images_with_data(self):
        """Test getting images after creating one"""
        success, response = self.run_test(
            "Get Images (With Data)",
            "GET",
            "images",
            200
        )
        
        if success and isinstance(response, list) and len(response) > 0:
            print(f"   ✅ Found {len(response)} images in database")
            return True
        elif success and isinstance(response, list):
            print(f"   ⚠️  Expected at least 1 image, found {len(response)}")
            return False
        
        return success

    def test_delete_image(self, image_id):
        """Test deleting an image"""
        if not image_id:
            print("   ⚠️  No image ID provided for deletion test")
            return False
            
        success, response = self.run_test(
            "Delete Image",
            "DELETE",
            f"images/{image_id}",
            200
        )
        
        if success:
            print(f"   ✅ Image {image_id} deleted successfully")
        
        return success

    def test_delete_nonexistent_image(self):
        """Test deleting a non-existent image"""
        fake_id = "non-existent-image-id"
        success, response = self.run_test(
            "Delete Non-existent Image",
            "DELETE",
            f"images/{fake_id}",
            404
        )
        
        if success:
            print(f"   ✅ Correctly returned 404 for non-existent image")
        
        return success

    def test_invalid_cloudinary_folder(self):
        """Test Cloudinary signature with invalid folder"""
        success, response = self.run_test(
            "Cloudinary Invalid Folder",
            "GET",
            "cloudinary/signature",
            400,
            params={"folder": "invalid/folder/path"}
        )
        
        if success:
            print(f"   ✅ Correctly rejected invalid folder path")
        
        return success

def main():
    print("🚀 Starting ficha.net Backend API Tests")
    print("=" * 50)
    
    tester = FichaAPITester()
    created_image_id = None
    
    # Test sequence
    tests = [
        ("Root Endpoint", tester.test_root_endpoint),
        ("Cloudinary Signature", tester.test_cloudinary_signature),
        ("Get Images (Empty)", tester.test_get_images_empty),
        ("Invalid Cloudinary Folder", tester.test_invalid_cloudinary_folder),
        ("Delete Non-existent Image", tester.test_delete_nonexistent_image),
    ]
    
    # Run basic tests
    for test_name, test_func in tests:
        try:
            test_func()
        except Exception as e:
            print(f"❌ Test '{test_name}' crashed: {str(e)}")
    
    # Test image creation and deletion
    try:
        success, image_id = tester.test_create_image()
        if success and image_id:
            created_image_id = image_id
            tester.test_get_images_with_data()
            tester.test_delete_image(image_id)
    except Exception as e:
        print(f"❌ Image CRUD tests crashed: {str(e)}")
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print("⚠️  Some tests failed. Check the details above.")
        
        # Print failed tests summary
        failed_tests = [test for test in tester.test_results if not test['success']]
        if failed_tests:
            print("\n❌ Failed Tests:")
            for test in failed_tests:
                print(f"   - {test['name']}: Expected {test['expected_status']}, got {test['actual_status']}")
        
        return 1

if __name__ == "__main__":
    sys.exit(main())