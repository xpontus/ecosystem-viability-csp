#!/usr/bin/env python3
"""
Main script demonstrating the generalized CSP ecosystem framework

Usage examples:
    python main.py --network example_network.json --params example_parameters.csv
    python main.py --actors actors.csv --flows flows.csv --params params.csv
Author: Pontus Svenson
License: MIT"""

import argparse
import sys
from pathlib import Path

from ecosystem_csp import EcosystemCSP
from file_parsers import (
    parse_network_json, parse_network_csv, 
    parse_parameters_csv, apply_parameters,
    create_example_files
)


def main():
    parser = argparse.ArgumentParser(
        description="Ecosystem CSP Feasibility Analyzer"
    )
    parser.add_argument('--network', help='Network JSON file')
    parser.add_argument('--actors', help='Actors CSV file')
    parser.add_argument('--flows', help='Flows CSV file') 
    parser.add_argument('--params', help='Parameters CSV file')
    parser.add_argument('--create-examples', action='store_true',
                       help='Create example files and exit')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose output')
    
    args = parser.parse_args()
    
    if args.create_examples:
        create_example_files()
        print("✅ Example files created:")
        print("  - data/example_network.json")  
        print("  - data/example_parameters.csv")
        print("\nRun with: python main.py --network data/example_network.json --params data/example_parameters.csv")
        return
    
    # Load network
    network = None
    if args.network:
        if not Path(args.network).exists():
            print(f"❌ Network file not found: {args.network}")
            sys.exit(1)
        network = parse_network_json(args.network)
        if args.verbose:
            print(f"📄 Loaded network from {args.network}")
    elif args.actors and args.flows:
        if not Path(args.actors).exists():
            print(f"❌ Actors file not found: {args.actors}")
            sys.exit(1)
        if not Path(args.flows).exists():
            print(f"❌ Flows file not found: {args.flows}")
            sys.exit(1)
        network = parse_network_csv(args.actors, args.flows)
        if args.verbose:
            print(f"📄 Loaded network from {args.actors} and {args.flows}")
    else:
        print("❌ Please specify either --network or both --actors and --flows")
        sys.exit(1)
    
    # Load parameters
    if args.params:
        if not Path(args.params).exists():
            print(f"❌ Parameters file not found: {args.params}")
            sys.exit(1)
        parameters = parse_parameters_csv(args.params)
        apply_parameters(network, parameters)
        if args.verbose:
            print(f"📄 Loaded parameters from {args.params}")
    
    # Display network info
    print(f"\n🏗️  Ecosystem Overview:")
    print(f"   Actors: {len(network.actors)}")
    print(f"   Flows:  {len(network.flows)}")
    
    if args.verbose:
        print(f"\n👥 Actors:")
        for actor_id, actor in network.actors.items():
            param_count = len(actor.parameters)
            print(f"   {actor_id} ({actor.actor_type}): {param_count} parameters")
        
        print(f"\n🔗 Value Flows:")
        for flow in network.flows:
            print(f"   {flow.from_actor} -> {flow.to_actor} ({flow.flow_type})")
    
    # Solve CSP
    print(f"\n🧮 Analyzing ecosystem feasibility...")
    csp = EcosystemCSP(network)
    result = csp.solve()
    
    # Display results
    status = result['status']
    print(f"\n{'='*50}")
    
    if status == 'FEASIBLE':
        print(f"✅ ECOSYSTEM STATUS: FEASIBLE")
        print(f"   This ecosystem configuration can work!")
        
        if args.verbose and 'solution' in result:
            print(f"\n📊 Solution Details:")
            sol = result['solution']
            for var_name, value in sol.items():
                if abs(value) > 1e-6:  # Only show non-zero values
                    print(f"   {var_name}: {value:.3f}")
                    
    elif status == 'INFEASIBLE':
        print(f"❌ ECOSYSTEM STATUS: INFEASIBLE")
        print(f"   This ecosystem configuration cannot work.")
        print(f"   Consider adjusting parameter intervals or constraints.")
        
    elif status == 'TIMEOUT':
        print(f"⏱️  ECOSYSTEM STATUS: TIMEOUT")
        print(f"   Analysis timed out - ecosystem is complex.")
        
    else:
        print(f"⚠️  ECOSYSTEM STATUS: {status}")
        print(f"   Unexpected solver status.")
    
    print(f"{'='*50}")
    
    if args.verbose:
        print(f"\n🔧 Technical Details:")
        print(f"   Variables: {result.get('num_variables', 'N/A')}")
        print(f"   Constraints: {result.get('num_constraints', 'N/A')}")
        print(f"   Solve time: {result.get('solve_time', 'N/A')} seconds")


def demo_original_uc1():
    """Demonstrate how the original UC1 maps to the generalized framework"""
    print("\n🔄 Demonstrating original UC1 with generalized framework...")
    
    # Create UC1 equivalent network
    from ecosystem_csp import EcosystemNetwork, create_actor
    
    network = EcosystemNetwork()
    
    # Add actors
    network.add_actor(create_actor("EV", "ev"))
    network.add_actor(create_actor("Aggregator", "agg")) 
    network.add_actor(create_actor("Need", "need"))
    
    # Add flows (simplified)
    network.add_flow("ev", "agg", "energy")
    network.add_flow("agg", "need", "energy")
    network.add_flow("need", "agg", "payment")
    network.add_flow("agg", "ev", "payment")
    
    # Set UC1 parameters
    from ecosystem_csp import Interval
    network.actors["ev"].parameters = {
        "invest": Interval(3.0, 8.0),
        "operating": Interval(0.5, 2.0)
    }
    network.actors["agg"].parameters = {
        "invest": Interval(1.0, 5.0), 
        "operating": Interval(0.2, 1.2)
    }
    network.actors["need"].parameters = {
        "invest": Interval(0.0, 2.0),
        "operating": Interval(0.0, 1.0)
    }
    
    # Set constraints
    network.actors["ev"].profit_min = 0.0
    network.actors["agg"].profit_min = 0.0
    network.actors["need"].profit_min = -1e6
    network.actors["need"].min_quantity = 8.0
    
    # Solve
    csp = EcosystemCSP(network)
    result = csp.solve()
    
    print(f"   UC1 via generalized framework: {result['status']}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        # No arguments - show usage and run demo
        print("🚀 Ecosystem CSP Analyzer")
        print("=" * 40)
        print("Usage:")
        print("  python main.py --create-examples")
        print("  python main.py --network data/example_network.json --params data/example_parameters.csv")
        print("  python main.py --actors data/actors.csv --flows data/flows.csv --params data/params.csv")
        print("")
        print("Options:")
        print("  --verbose, -v    Show detailed output")
        print("  --create-examples Create example input files")
        print("")
        
        demo_original_uc1()
        
        print("\n💡 To get started:")
        print("   1. python main.py --create-examples")
        print("   2. python main.py --network data/example_network.json --params data/example_parameters.csv -v")
    else:
        main()