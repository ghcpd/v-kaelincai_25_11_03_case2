"""
Test Suite for Optimized Implementation
Tests the post-optimization data processing module
"""

import json
import sys
import os
import time
from typing import Dict, Any, List

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from optimized_code import process_data_pipeline


class TestRunner:
    def __init__(self, test_data_path: str, log_path: str, performance_path: str):
        self.test_data_path = test_data_path
        self.log_path = log_path
        self.performance_path = performance_path
        self.results = []
        self.performance_data = []
    
    def load_test_data(self) -> List[Dict[str, Any]]:
        """Load test cases from JSON file."""
        with open(self.test_data_path, 'r') as f:
            return json.load(f)
    
    def compare_results(self, actual: Any, expected: Any, field: str = None) -> tuple:
        """
        Compare actual and expected results.
        Returns (is_match, message)
        """
        if field == "duplicates":
            # For duplicates, order doesn't matter
            actual_set = set(actual) if isinstance(actual, list) else set()
            expected_set = set(expected) if isinstance(expected, list) else set()
            if actual_set == expected_set:
                return True, "Match"
            else:
                return False, f"Expected {expected_set}, got {actual_set}"
        
        elif field == "filtered_data" or field == "search_results" or field == "sorted_data" or field == "merged_data":
            # Compare list of dicts
            if len(actual) != len(expected):
                return False, f"Length mismatch: expected {len(expected)}, got {len(actual)}"
            
            # For sorted data, order matters
            if field == "sorted_data":
                for i, (a, e) in enumerate(zip(actual, expected)):
                    if a != e:
                        return False, f"Mismatch at index {i}"
                return True, "Match"
            else:
                # For other lists, convert to sets of tuples for comparison
                try:
                    actual_set = {json.dumps(item, sort_keys=True) for item in actual}
                    expected_set = {json.dumps(item, sort_keys=True) for item in expected}
                    if actual_set == expected_set:
                        return True, "Match"
                    else:
                        return False, "Content mismatch"
                except:
                    return False, "Comparison error"
        
        elif field == "aggregated_data":
            # Compare dictionaries with float values
            if set(actual.keys()) != set(expected.keys()):
                return False, f"Key mismatch: expected {set(expected.keys())}, got {set(actual.keys())}"
            
            for key in expected:
                if abs(actual[key] - expected[key]) > 0.01:
                    return False, f"Value mismatch for key '{key}': expected {expected[key]}, got {actual[key]}"
            
            return True, "Match"
        
        elif field == "statistics":
            # Compare statistics with tolerance
            if set(actual.keys()) != set(expected.keys()):
                return False, f"Key mismatch"
            
            for key in expected:
                if key == "count":
                    if actual[key] != expected[key]:
                        return False, f"Count mismatch"
                else:
                    # Allow small floating point differences
                    if abs(actual[key] - expected[key]) > 0.1:
                        return False, f"Value mismatch for '{key}'"
            
            return True, "Match"
        
        else:
            # Direct comparison
            if actual == expected:
                return True, "Match"
            else:
                return False, f"Expected {expected}, got {actual}"
    
    def run_test_case(self, test_case: Dict[str, Any]) -> Dict[str, Any]:
        """Run a single test case and return results."""
        test_id = test_case.get("test_case_id", "unknown")
        description = test_case.get("description", "")
        input_data = test_case.get("input", {})
        expected_output = test_case.get("expected_output", {})
        
        print(f"\n{'='*70}")
        print(f"Test Case {test_id}: {description}")
        print(f"{'='*70}")
        
        try:
            # Run the processing pipeline
            start_time = time.time()
            actual_output = process_data_pipeline(input_data)
            execution_time = time.time() - start_time
            
            # Check for errors
            if "error" in actual_output:
                return {
                    "test_id": test_id,
                    "description": description,
                    "status": "ERROR",
                    "error": actual_output["error"],
                    "execution_time": execution_time
                }
            
            # Compare each expected field
            all_match = True
            comparison_results = {}
            
            for field, expected_value in expected_output.items():
                if field == "record_count":
                    # Just verify it exists
                    if field in actual_output:
                        comparison_results[field] = "Present"
                    else:
                        comparison_results[field] = "Missing"
                        all_match = False
                else:
                    if field in actual_output:
                        is_match, message = self.compare_results(
                            actual_output[field], 
                            expected_value, 
                            field
                        )
                        comparison_results[field] = message
                        if not is_match:
                            all_match = False
                    else:
                        comparison_results[field] = "Missing"
                        all_match = False
            
            status = "PASS" if all_match else "FAIL"
            
            result = {
                "test_id": test_id,
                "description": description,
                "status": status,
                "execution_time": execution_time,
                "comparisons": comparison_results
            }
            
            # Store performance data
            self.performance_data.append({
                "test_id": test_id,
                "execution_time": execution_time,
                "record_count": actual_output.get("record_count", 0)
            })
            
            print(f"Status: {status}")
            print(f"Execution Time: {execution_time:.4f} seconds")
            print(f"Comparisons: {json.dumps(comparison_results, indent=2)}")
            
            return result
        
        except Exception as e:
            print(f"EXCEPTION: {str(e)}")
            return {
                "test_id": test_id,
                "description": description,
                "status": "EXCEPTION",
                "error": str(e),
                "execution_time": 0
            }
    
    def run_all_tests(self):
        """Run all test cases and generate reports."""
        print("="*70)
        print("OPTIMIZED IMPLEMENTATION TEST SUITE")
        print("="*70)
        
        # Load test data
        test_cases = self.load_test_data()
        print(f"\nLoaded {len(test_cases)} test cases")
        
        # Run each test
        for test_case in test_cases:
            result = self.run_test_case(test_case)
            self.results.append(result)
        
        # Generate summary
        self.generate_summary()
        
        # Save logs
        self.save_logs()
        
        # Save performance data
        self.save_performance()
    
    def generate_summary(self):
        """Generate and print test summary."""
        total = len(self.results)
        passed = sum(1 for r in self.results if r["status"] == "PASS")
        failed = sum(1 for r in self.results if r["status"] == "FAIL")
        errors = sum(1 for r in self.results if r["status"] in ["ERROR", "EXCEPTION"])
        
        total_time = sum(r.get("execution_time", 0) for r in self.results)
        avg_time = total_time / total if total > 0 else 0
        
        print("\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        print(f"Total Tests: {total}")
        print(f"Passed: {passed} ({passed/total*100:.1f}%)")
        print(f"Failed: {failed} ({failed/total*100:.1f}%)")
        print(f"Errors: {errors} ({errors/total*100:.1f}%)")
        print(f"Total Execution Time: {total_time:.4f} seconds")
        print(f"Average Execution Time: {avg_time:.4f} seconds")
        print("="*70)
        
        # Print failed tests
        if failed > 0 or errors > 0:
            print("\nFAILED/ERROR TESTS:")
            for r in self.results:
                if r["status"] in ["FAIL", "ERROR", "EXCEPTION"]:
                    print(f"  - Test {r['test_id']}: {r['description']}")
                    if "error" in r:
                        print(f"    Error: {r['error']}")
                    if "comparisons" in r:
                        print(f"    Comparisons: {r['comparisons']}")
    
    def save_logs(self):
        """Save test results to log file."""
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
        
        with open(self.log_path, 'w') as f:
            f.write("OPTIMIZED IMPLEMENTATION TEST LOG\n")
            f.write("="*70 + "\n\n")
            
            for result in self.results:
                f.write(f"Test {result['test_id']}: {result['description']}\n")
                f.write(f"Status: {result['status']}\n")
                f.write(f"Execution Time: {result.get('execution_time', 0):.4f}s\n")
                
                if "comparisons" in result:
                    f.write(f"Comparisons:\n")
                    for field, status in result["comparisons"].items():
                        f.write(f"  {field}: {status}\n")
                
                if "error" in result:
                    f.write(f"Error: {result['error']}\n")
                
                f.write("\n" + "-"*70 + "\n\n")
            
            # Summary
            total = len(self.results)
            passed = sum(1 for r in self.results if r["status"] == "PASS")
            failed = sum(1 for r in self.results if r["status"] == "FAIL")
            errors = sum(1 for r in self.results if r["status"] in ["ERROR", "EXCEPTION"])
            total_time = sum(r.get("execution_time", 0) for r in self.results)
            
            f.write("="*70 + "\n")
            f.write("SUMMARY\n")
            f.write("="*70 + "\n")
            f.write(f"Total: {total}\n")
            f.write(f"Passed: {passed} ({passed/total*100:.1f}%)\n")
            f.write(f"Failed: {failed} ({failed/total*100:.1f}%)\n")
            f.write(f"Errors: {errors} ({errors/total*100:.1f}%)\n")
            f.write(f"Total Time: {total_time:.4f}s\n")
        
        print(f"\nLog saved to: {self.log_path}")
    
    def save_performance(self):
        """Save performance metrics."""
        os.makedirs(os.path.dirname(self.performance_path), exist_ok=True)
        
        with open(self.performance_path, 'w') as f:
            f.write("OPTIMIZED IMPLEMENTATION PERFORMANCE METRICS\n")
            f.write("="*70 + "\n\n")
            
            for perf in self.performance_data:
                f.write(f"Test {perf['test_id']}:\n")
                f.write(f"  Execution Time: {perf['execution_time']:.6f} seconds\n")
                f.write(f"  Record Count: {perf['record_count']}\n")
                f.write("\n")
            
            total_time = sum(p['execution_time'] for p in self.performance_data)
            avg_time = total_time / len(self.performance_data) if self.performance_data else 0
            
            f.write("="*70 + "\n")
            f.write("PERFORMANCE SUMMARY\n")
            f.write("="*70 + "\n")
            f.write(f"Total Execution Time: {total_time:.6f} seconds\n")
            f.write(f"Average Execution Time: {avg_time:.6f} seconds\n")
            f.write(f"Min Execution Time: {min(p['execution_time'] for p in self.performance_data):.6f} seconds\n")
            f.write(f"Max Execution Time: {max(p['execution_time'] for p in self.performance_data):.6f} seconds\n")
        
        print(f"Performance data saved to: {self.performance_path}")


if __name__ == "__main__":
    # Paths - use shared test data from project_a
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    workspace_dir = os.path.dirname(base_dir)
    test_data_path = os.path.join(workspace_dir, "project_a", "data", "test_data.json")
    log_path = os.path.join(base_dir, "logs", "test_log_optimized.txt")
    performance_path = os.path.join(base_dir, "performance", "performance_optimized.txt")
    
    # Run tests
    runner = TestRunner(test_data_path, log_path, performance_path)
    runner.run_all_tests()
