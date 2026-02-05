# Ecosystem CSP Framework

A generalized constraint satisfaction problem (CSP) framework for analyzing ecosystem feasibility with multiple actors, value flows, and economic constraints.

## Overview

This framework allows you to:
- Model ecosystems with different actor types (EV, Aggregator, Need, etc.)
- Define value flows (energy, payments) between actors
- Specify parameter intervals and constraints for each actor
- Automatically generate and solve CSP feasibility problems
- Input network topology and parameters from files (JSON/CSV)

## Quick Start

### 1. Create Example Files
```bash
python main.py --create-examples
```

### 2. Analyze Ecosystem Feasibility
```bash
python main.py --network data/example_network.json --params data/example_parameters.csv --verbose
```

### 3. Use CSV Format
```bash
python main.py --actors data/actors.csv --flows data/flows.csv --params data/params.csv
```

## File Formats

### Network Topology (JSON)
```json
{
  "actors": [
    {"id": "ev1", "type": "EV"},
    {"id": "agg1", "type": "Aggregator"},
    {"id": "need1", "type": "Need"}
  ],
  "flows": [
    {"from": "ev1", "to": "agg1", "type": "energy"},
    {"from": "agg1", "to": "need1", "type": "energy"},
    {"from": "need1", "to": "agg1", "type": "payment"},
    {"from": "agg1", "to": "ev1", "type": "payment"}
  ]
}
```

### Actor Parameters (CSV)
```csv
actor_id,parameter,min_value,max_value,special
ev1,invest,3.0,8.0,
ev1,operating,0.5,2.0,
ev1,profit_min,0.0,0.0,constraint
agg1,invest,1.0,5.0,
agg1,operating,0.2,1.2,
agg1,profit_min,0.0,0.0,constraint
need1,min_quantity,8.0,8.0,constraint
```

### Alternative: Separate Actor/Flow Files

**actors.csv:**
```csv
actor_id,actor_type
ev1,EV
agg1,Aggregator
need1,Need
```

**flows.csv:**
```csv
from_actor,to_actor,flow_type
ev1,agg1,energy
agg1,need1,energy
need1,agg1,payment
agg1,ev1,payment
```

## Actor Types

### EV (Electric Vehicle)
- **Parameters**: `invest` (investment cost), `operating` (operating cost)
- **Constraints**: `profit_min` (minimum profit requirement)
- **Behavior**: Can provide energy, requires payment

### Aggregator
- **Parameters**: `invest`, `operating` 
- **Constraints**: `profit_min`
- **Behavior**: Intermediary between EVs and needs

### Need
- **Parameters**: `invest`, `operating`
- **Constraints**: `min_quantity` (minimum energy requirement), `profit_min`
- **Behavior**: Requires energy, provides payment

## Technical Details

### CSP Formulation
The framework automatically generates:
1. **Variables**: Investment/operating decisions, quantities, prices, payments
2. **Bounds**: From parameter intervals
3. **Constraints**: 
   - Flow balance (energy conservation)
   - Economic constraints (profit requirements)
   - McCormick relaxation for bilinear terms (payment = price × quantity)

### Solver
- Uses SciPy MILP with HiGHS backend
- Focuses on feasibility checking, not optimization
- Returns FEASIBLE/INFEASIBLE status

## Files

### Core Framework
- `ecosystem_csp.py` - Core CSP framework with Actor classes
- `file_parsers.py` - JSON/CSV parsers for network and parameters  
- `main.py` - Command-line interface
- `run_tests.py` - Comprehensive test suite

### Data Files
- `data/` - All configuration files and test data
  - Network topology files (`*.json`)
  - Parameter files (`*.csv`)
  - See [data/README.md](data/README.md) for details

### Old/Archive Code
- `old/` - Original UC1 V2G model (archived for reference)
  - Includes old test runner (`test_legacy.py`)

## Usage Examples

### Basic Analysis
```bash
# Check if ecosystem configuration is feasible
python main.py --network data/my_network.json --params data/my_params.csv
```

### Verbose Output
```bash
# Get detailed information about actors, flows, and solution
python main.py --network data/my_network.json --params data/my_params.csv --verbose
```

### Create Templates
```bash
# Generate example files to use as templates
python main.py --create-examples
```

## Extending the Framework

### Add New Actor Types
```python
class MyActor(Actor):
    def __init__(self, actor_id: str):
        super().__init__(actor_id, "MyActor")
        # Set default parameters and constraints
```

### Support New File Formats
```python
def parse_network_xml(file_path: str) -> EcosystemNetwork:
    # Custom parser implementation
    pass
```

### Add Custom Constraints
```python
def generate_custom_constraints(self) -> List[LinearConstraint]:
    # Add domain-specific constraints
    pass
```

## Comparison with Original UC1

| Aspect | Original UC1 | Generalized Framework |
|--------|--------------|----------------------|
| Actors | Fixed 3 actors | Configurable N actors |
| Parameters | Hardcoded | File-based |
| Topology | Fixed network | Configurable flows |
| Extensibility | Limited | High |
| Input Format | Python code | JSON/CSV files |

## Future Enhancements

- [ ] Full DrawIO XML parser
- [ ] Web interface for network design
- [ ] Optimization objectives (beyond feasibility)
- [ ] Uncertainty modeling
- [ ] Real-time parameter updates
- [ ] Multi-objective analysis