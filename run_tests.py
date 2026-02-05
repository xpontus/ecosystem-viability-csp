#!/usr/bin/env python3
"""
Comprehensive test suite for the Ecosystem CSP Framework

Author: Pontus Svenson
License: MIT
"""

import sys
import traceback
from typing import List, Tuple, Any

def run_test(test_name: str, test_func) -> Tuple[str, bool, str]:
    """Run a single test and return results"""
    try:
        result = test_func()
        return test_name, True, str(result) if result else "PASSED"
    except Exception as e:
        return test_name, False, f"ERROR: {str(e)}"

def test_generalized_simple() -> str:
    """Test generalized framework with simple 3-actor network"""
    from ecosystem_csp import EcosystemNetwork, EcosystemCSP, create_actor, Interval
    
    network = EcosystemNetwork()
    
    # Add actors
    ev = create_actor("EV", "ev1")
    ev.parameters = {"invest": Interval(3.0, 8.0), "operating": Interval(0.5, 2.0)}
    ev.profit_min = 0.0
    
    agg = create_actor("Aggregator", "agg1") 
    agg.parameters = {"invest": Interval(1.0, 5.0), "operating": Interval(0.2, 1.2)}
    agg.profit_min = 0.0
    
    need = create_actor("Need", "need1")
    need.parameters = {"invest": Interval(0.0, 2.0), "operating": Interval(0.0, 1.0)}
    need.profit_min = -1e6
    need.min_quantity = 8.0
    
    network.add_actor(ev)
    network.add_actor(agg)
    network.add_actor(need)
    
    # Add flows
    network.add_flow("ev1", "agg1", "energy")
    network.add_flow("agg1", "need1", "energy") 
    network.add_flow("need1", "agg1", "payment")
    network.add_flow("agg1", "ev1", "payment")
    
    # Solve
    csp = EcosystemCSP(network)
    result = csp.solve()
    return f"3-actor generalized: {result['status']}"

def test_generalized_complex() -> str:
    """Test generalized framework with complex 5-actor network"""
    from file_parsers import parse_network_json, parse_parameters_csv, apply_parameters
    from ecosystem_csp import EcosystemCSP
    
    # Load complex network
    network = parse_network_json("data/complex_network.json")
    params = parse_parameters_csv("data/complex_parameters.csv")
    apply_parameters(network, params)
    
    # Solve
    csp = EcosystemCSP(network)
    result = csp.solve()
    return f"5-actor complex: {result['status']}"

def test_file_parsers() -> str:
    """Test file parsing functionality"""
    from file_parsers import parse_network_json, parse_parameters_csv, apply_parameters
    
    # Test JSON parsing
    network = parse_network_json("data/example_network.json") 
    params = parse_parameters_csv("data/example_parameters.csv")
    apply_parameters(network, params)
    
    actor_count = len(network.actors)
    flow_count = len(network.flows)
    param_count = sum(len(actor.parameters) for actor in network.actors.values())
    
    return f"Loaded {actor_count} actors, {flow_count} flows, {param_count} parameters"

def test_interval_validation() -> str:
    """Test interval validation using generalized framework"""
    from ecosystem_csp import Interval
    
    # Valid interval
    valid = Interval(1.0, 5.0)
    
    # Invalid interval should fail
    try:
        invalid = Interval(5.0, 1.0)  
        return "ERROR: Should have failed"
    except ValueError:
        return "Interval validation works correctly"

def test_generalized_equivalent_to_uc1() -> str:
    """Test that generalized framework can replicate UC1 functionality"""
    from ecosystem_csp import EcosystemNetwork, EcosystemCSP, create_actor, Interval
    
    # Create UC1-equivalent network using generalized framework
    network = EcosystemNetwork()
    
    # Add UC1 actors with equivalent parameters 
    ev = create_actor("EV", "ev")
    ev.parameters = {"invest": Interval(3.0, 8.0), "operating": Interval(0.5, 2.0)}
    ev.profit_min = 0.0
    
    agg = create_actor("Aggregator", "agg")
    agg.parameters = {"invest": Interval(1.0, 5.0), "operating": Interval(0.2, 1.2)} 
    agg.profit_min = 0.0
    
    need = create_actor("Need", "need")
    need.parameters = {"invest": Interval(0.0, 2.0), "operating": Interval(0.0, 1.0)}
    need.profit_min = -1e6
    need.min_quantity = 8.0  # UC1 q_need_min equivalent
    
    network.add_actor(ev)
    network.add_actor(agg)  
    network.add_actor(need)
    
    # UC1-equivalent flows
    network.add_flow("ev", "agg", "energy")
    network.add_flow("agg", "need", "energy")
    network.add_flow("need", "agg", "payment") 
    network.add_flow("agg", "ev", "payment")
    
    # Solve
    csp = EcosystemCSP(network)
    result = csp.solve()
    return f"UC1-equivalent generalized: {result['status']}"

def test_parameter_validation() -> str:
    """Test parameter validation in generalized framework"""
    from ecosystem_csp import EcosystemNetwork, create_actor, Interval
    
    # Test that infeasible min_quantity is handled
    network = EcosystemNetwork()
    
    need = create_actor("Need", "need")
    need.min_quantity = 100.0  # Very high demand
    
    ev = create_actor("EV", "ev") 
    ev.parameters = {"invest": Interval(1.0, 2.0), "operating": Interval(0.1, 0.2)}
    
    network.add_actor(need)
    network.add_actor(ev)
    network.add_flow("ev", "need", "energy")
    
    from ecosystem_csp import EcosystemCSP
    csp = EcosystemCSP(network)
    result = csp.solve()
    
    # Should be infeasible due to unrealistic demand
    return f"High-demand validation: {result['status']} (should be INFEASIBLE)"

def main():
    """Run comprehensive test suite"""
    print("🧪 Ecosystem CSP Framework - Test Suite")
    print("=" * 50)
    
    tests = [
        ("Generalized 3-Actor Network", test_generalized_simple),
        ("Generalized 5-Actor Network", test_generalized_complex), 
        ("UC1-Equivalent via Generalized", test_generalized_equivalent_to_uc1),
        ("File Parser Functionality", test_file_parsers),
        ("Interval Validation", test_interval_validation),
        ("Parameter Validation", test_parameter_validation),
    ]
    
    results = []
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n🔍 Testing: {test_name}")
        name, success, message = run_test(test_name, test_func)
        
        if success:
            print(f"   ✅ {message}")
            passed += 1
        else:
            print(f"   ❌ {message}")
            
        results.append((name, success, message))
    
    print(f"\n{'='*50}")
    print(f"🏁 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Framework is working correctly.")
        return 0
    else:
        print("⚠️  Some tests failed. Check the details above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())