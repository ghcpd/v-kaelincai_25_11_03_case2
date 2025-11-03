"""
Original Implementation - Data Processing Module (Pre-Optimization)

This module demonstrates common performance issues and inefficiencies:
- Inefficient algorithms (nested loops, O(n^2) operations)
- Poor data structure choices (lists instead of sets/dicts)
- Redundant computations
- Lack of caching
- Suboptimal string operations
- No input validation
- Memory inefficient operations
"""

import json
import time
from typing import List, Dict, Any


class DataProcessor:
    """
    Original data processor with multiple inefficiencies.
    Handles data analysis, filtering, and aggregation tasks.
    """
    
    def __init__(self):
        self.data = []
        self.cache = []  # Inefficient cache implementation
    
    def load_data(self, data: List[Dict[str, Any]]) -> bool:
        """Load data into the processor (inefficient)."""
        try:
            # Inefficient: rebuilding list every time
            self.data = []
            for item in data:
                self.data.append(item)
            return True
        except Exception as e:
            print(f"Error loading data: {e}")
            return False
    
    def find_duplicates(self, field: str) -> List[Any]:
        """
        Find duplicate values in a specific field.
        Inefficiency: O(n^2) nested loop approach
        """
        duplicates = []
        values = []
        
        # Extract all values (inefficient)
        for item in self.data:
            if field in item:
                values.append(item[field])
        
        # Find duplicates using nested loops (O(n^2))
        for i in range(len(values)):
            for j in range(i + 1, len(values)):
                if values[i] == values[j]:
                    if values[i] not in duplicates:
                        duplicates.append(values[i])
        
        return duplicates
    
    def filter_by_criteria(self, criteria: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Filter data by multiple criteria.
        Inefficiency: Multiple passes through data, no indexing
        """
        if not criteria:
            return []
        
        result = self.data.copy()  # Unnecessary full copy
        
        # Inefficient: multiple iterations
        for key, value in criteria.items():
            temp_result = []
            for item in result:
                if key in item and item[key] == value:
                    temp_result.append(item)
            result = temp_result
        
        return result
    
    def aggregate_sum(self, group_by: str, sum_field: str) -> Dict[str, float]:
        """
        Aggregate data by grouping and summing.
        Inefficiency: Repeated lookups in list
        """
        result = {}
        
        # Inefficient grouping
        for item in self.data:
            if group_by in item and sum_field in item:
                key = str(item[group_by])  # Inefficient string conversion every time
                
                # Check if key exists (inefficient)
                found = False
                for existing_key in result.keys():
                    if existing_key == key:
                        found = True
                        result[existing_key] += float(item[sum_field])
                        break
                
                if not found:
                    result[key] = float(item[sum_field])
        
        return result
    
    def search_records(self, search_term: str, search_fields: List[str]) -> List[Dict[str, Any]]:
        """
        Search for records containing a term in specified fields.
        Inefficiency: Repeated string operations, case-sensitive
        """
        results = []
        
        # Inefficient nested loops
        for item in self.data:
            for field in search_fields:
                if field in item:
                    # Inefficient string conversion and search
                    value_str = str(item[field])
                    # Multiple string operations
                    if value_str.find(search_term) != -1:
                        # Check if already in results (O(n) operation)
                        is_duplicate = False
                        for existing in results:
                            if existing == item:
                                is_duplicate = True
                                break
                        if not is_duplicate:
                            results.append(item)
        
        return results
    
    def calculate_statistics(self, numeric_field: str) -> Dict[str, float]:
        """
        Calculate basic statistics for a numeric field.
        Inefficiency: Multiple passes, no error handling
        """
        values = []
        
        # Extract values (inefficient)
        for item in self.data:
            if numeric_field in item:
                values.append(float(item[numeric_field]))
        
        if len(values) == 0:
            return {}
        
        # Calculate statistics with multiple passes
        total = 0
        for v in values:
            total += v
        mean = total / len(values)
        
        # Find min (inefficient)
        min_val = values[0]
        for v in values:
            if v < min_val:
                min_val = v
        
        # Find max (inefficient)
        max_val = values[0]
        for v in values:
            if v > max_val:
                max_val = v
        
        # Calculate variance (inefficient)
        variance_sum = 0
        for v in values:
            variance_sum += (v - mean) ** 2
        variance = variance_sum / len(values)
        
        return {
            "mean": mean,
            "min": min_val,
            "max": max_val,
            "variance": variance,
            "count": len(values)
        }
    
    def sort_by_field(self, field: str, reverse: bool = False) -> List[Dict[str, Any]]:
        """
        Sort data by a specific field.
        Inefficiency: Bubble sort implementation (O(n^2))
        """
        result = self.data.copy()
        n = len(result)
        
        # Bubble sort (inefficient for large datasets)
        for i in range(n):
            for j in range(0, n - i - 1):
                if field in result[j] and field in result[j + 1]:
                    val1 = result[j][field]
                    val2 = result[j + 1][field]
                    
                    if (not reverse and val1 > val2) or (reverse and val1 < val2):
                        # Swap
                        temp = result[j]
                        result[j] = result[j + 1]
                        result[j + 1] = temp
        
        return result
    
    def merge_datasets(self, other_data: List[Dict[str, Any]], key: str) -> List[Dict[str, Any]]:
        """
        Merge two datasets on a common key.
        Inefficiency: O(n^2) nested loop join
        """
        result = []
        
        # Nested loop join (very inefficient)
        for item1 in self.data:
            for item2 in other_data:
                if key in item1 and key in item2:
                    if item1[key] == item2[key]:
                        # Merge dictionaries (inefficient)
                        merged = {}
                        for k, v in item1.items():
                            merged[k] = v
                        for k, v in item2.items():
                            if k != key:
                                merged[k + "_other"] = v
                        result.append(merged)
        
        return result
    
    def get_data_size(self) -> int:
        """Return the number of records."""
        return len(self.data)


def process_data_pipeline(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main processing pipeline.
    Orchestrates various operations on input data.
    """
    try:
        processor = DataProcessor()
        
        # Load data
        records = input_data.get("records", [])
        if not processor.load_data(records):
            return {"error": "Failed to load data"}
        
        operation = input_data.get("operation", "")
        params = input_data.get("params", {})
        
        start_time = time.time()
        
        if operation == "find_duplicates":
            field = params.get("field", "")
            result = processor.find_duplicates(field)
            output = {"duplicates": result}
        
        elif operation == "filter":
            criteria = params.get("criteria", {})
            result = processor.filter_by_criteria(criteria)
            output = {"filtered_data": result}
        
        elif operation == "aggregate":
            group_by = params.get("group_by", "")
            sum_field = params.get("sum_field", "")
            result = processor.aggregate_sum(group_by, sum_field)
            output = {"aggregated_data": result}
        
        elif operation == "search":
            search_term = params.get("search_term", "")
            search_fields = params.get("search_fields", [])
            result = processor.search_records(search_term, search_fields)
            output = {"search_results": result}
        
        elif operation == "statistics":
            numeric_field = params.get("numeric_field", "")
            result = processor.calculate_statistics(numeric_field)
            output = {"statistics": result}
        
        elif operation == "sort":
            field = params.get("field", "")
            reverse = params.get("reverse", False)
            result = processor.sort_by_field(field, reverse)
            output = {"sorted_data": result}
        
        elif operation == "merge":
            other_data = params.get("other_data", [])
            key = params.get("key", "")
            result = processor.merge_datasets(other_data, key)
            output = {"merged_data": result}
        
        else:
            output = {"error": f"Unknown operation: {operation}"}
        
        execution_time = time.time() - start_time
        output["execution_time"] = execution_time
        output["record_count"] = processor.get_data_size()
        
        return output
    
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    # Simple test
    test_data = {
        "records": [
            {"id": 1, "name": "Alice", "score": 85, "category": "A"},
            {"id": 2, "name": "Bob", "score": 92, "category": "B"},
            {"id": 3, "name": "Charlie", "score": 85, "category": "A"}
        ],
        "operation": "find_duplicates",
        "params": {"field": "score"}
    }
    
    result = process_data_pipeline(test_data)
    print(json.dumps(result, indent=2))
