# Production-Ready Test Suite for Multi-Agent Tourism System
import requests
import json
import time
from typing import Dict, Any

BASE_URL = "http://localhost:8000"


class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'


def print_section(title: str):
    """Print a formatted section header"""
    print(f"\n{Colors.BLUE}{'='*70}")
    print(f"{title}")
    print(f"{'='*70}{Colors.RESET}\n")


def print_success(message: str):
    """Print success message"""
    print(f"{Colors.GREEN}✅ {message}{Colors.RESET}")


def print_error(message: str):
    """Print error message"""
    print(f"{Colors.RED}❌ {message}{Colors.RESET}")


def print_info(message: str):
    """Print info message"""
    print(f"{Colors.YELLOW}ℹ️  {message}{Colors.RESET}")


def test_health_endpoint():
    """Test the health check endpoint"""
    print_section("TEST 1: Health Check")
    
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            print_success(f"Health endpoint accessible")
            print_info(f"Status: {data.get('status')}")
            print_info(f"All agents initialized: {all(data.get('agents', {}).values())}")
            return True
        else:
            print_error(f"Health check failed: {response.status_code}")
            return False
            
    except Exception as e:
        print_error(f"Health check error: {e}")
        return False


def test_root_endpoint():
    """Test the root endpoint"""
    print_section("TEST 2: Root Endpoint")
    
    try:
        response = requests.get(f"{BASE_URL}/", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            print_success("Root endpoint accessible")
            print_info(f"System: {data.get('system')}")
            print_info(f"Version: {data.get('version')}")
            print_info(f"Architecture: {len(data.get('architecture', {}))} components")
            return True
        else:
            print_error(f"Root endpoint failed: {response.status_code}")
            return False
            
    except Exception as e:
        print_error(f"Root endpoint error: {e}")
        return False


def test_tourism_query(query: str, test_name: str):
    """Test a tourism query"""
    print_section(f"TEST: {test_name}")
    print_info(f"Query: \"{query}\"")
    
    try:
        start_time = time.time()
        response = requests.post(
            f"{BASE_URL}/tourism/query",
            json={"input": query},
            timeout=60
        )
        elapsed_time = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            print_success(f"Query successful ({elapsed_time:.2f}s)")
            print_info(f"City extracted: {data.get('city')}")
            print_info(f"Message: {data.get('message')[:100]}...")
            
            if data.get('coordinates'):
                coords = data['coordinates']
                print_info(f"Coordinates: {coords['latitude']:.4f}, {coords['longitude']:.4f}")
            
            if data.get('weather'):
                weather = data['weather']
                print_info(f"Weather: {weather['temperature']}°C, {weather.get('precipitation_probability', 'N/A')}% rain")
            
            if data.get('places'):
                places = data['places']
                print_info(f"Places found: {len(places)}")
                for place in places[:3]:
                    print(f"  • {place['name']}")
            
            return True
        else:
            print_error(f"Query failed: {response.status_code}")
            print_error(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print_error(f"Query error: {e}")
        return False


def test_edge_cases():
    """Test edge cases and error handling"""
    print_section("TEST: Edge Cases")
    
    # Test 1: Empty query
    print_info("Testing empty query...")
    try:
        response = requests.post(
            f"{BASE_URL}/tourism/query",
            json={"input": ""},
            timeout=10
        )
        if response.status_code == 422:  # Validation error expected
            print_success("Empty query validation working")
        else:
            print_error(f"Unexpected response for empty query: {response.status_code}")
    except Exception as e:
        print_error(f"Empty query test error: {e}")
    
    # Test 2: Invalid city
    print_info("Testing invalid city...")
    try:
        response = requests.post(
            f"{BASE_URL}/tourism/query",
            json={"input": "Tell me about XyZabc123 city"},
            timeout=30
        )
        if response.status_code == 200:
            data = response.json()
            if data.get('error'):
                print_success("Invalid city handled gracefully")
            else:
                print_info("Invalid city returned valid data (geocoder found something)")
        else:
            print_error(f"Invalid city test failed: {response.status_code}")
    except Exception as e:
        print_error(f"Invalid city test error: {e}")


def run_comprehensive_tests():
    """Run all tests"""
    print(f"\n{Colors.BLUE}")
    print("╔═══════════════════════════════════════════════════════════════╗")
    print("║     MULTI-AGENT TOURISM SYSTEM - COMPREHENSIVE TEST SUITE    ║")
    print("║                  Inkle AI Internship Assessment               ║")
    print("╚═══════════════════════════════════════════════════════════════╝")
    print(f"{Colors.RESET}")
    
    print_info(f"Target: {BASE_URL}")
    print_info("Starting tests...\n")
    
    results = []
    
    # System tests
    results.append(("Health Check", test_health_endpoint()))
    results.append(("Root Endpoint", test_root_endpoint()))
    
    # Tourism query tests
    test_cases = [
        ("Weather in Paris", "Weather Query - Simple"),
        ("Show me places to visit in Tokyo", "Places Query - Simple"),
        ("I'm going to London, tell me weather and attractions", "Combined Query"),
        ("What's the weather like in New York?", "Weather Query - Conversational"),
        ("Tourist attractions in Rome", "Places Query - Conversational"),
        ("Tell me about Bangalore", "Ambiguous Query - Should default to both"),
    ]
    
    for query, test_name in test_cases:
        results.append((test_name, test_tourism_query(query, test_name)))
        time.sleep(2)  # Rate limiting
    
    # Edge cases
    test_edge_cases()
    
    # Summary
    print_section("TEST SUMMARY")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = f"{Colors.GREEN}PASS{Colors.RESET}" if result else f"{Colors.RED}FAIL{Colors.RESET}"
        print(f"{test_name:.<50} {status}")
    
    print(f"\n{Colors.BLUE}Total: {passed}/{total} tests passed{Colors.RESET}")
    
    if passed == total:
        print(f"\n{Colors.GREEN}{'='*70}")
        print("🎉 ALL TESTS PASSED! System is production-ready!")
        print(f"{'='*70}{Colors.RESET}\n")
    else:
        print(f"\n{Colors.YELLOW}{'='*70}")
        print(f"⚠️  {total - passed} test(s) failed. Review logs above.")
        print(f"{'='*70}{Colors.RESET}\n")


if __name__ == "__main__":
    print_info("Make sure the server is running: uvicorn main:app --reload")
    input("Press Enter to start tests...")
    run_comprehensive_tests()
