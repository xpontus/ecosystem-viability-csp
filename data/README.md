# Data Files

This directory contains all configuration files and test data for the Ecosystem CSP Framework.

## Network Configuration Files

### Example Networks
- **example_network.json** - Basic 4-actor network (2 EVs, 1 Aggregator, 1 Need)
- **feasible_network.json** - Simple 3-actor network for basic testing
- **complex_network.json** - Complex 5-actor network (2 EVs, 2 Aggregators, 1 Need)

### Parameter Files
- **example_parameters.csv** - Parameters for example_network.json
- **feasible_parameters.csv** - Parameters for feasible_network.json  
- **complex_parameters.csv** - Parameters for complex_network.json

## File Formats

### Network JSON Format
```json
{
  "actors": [
    {"id": "ev1", "type": "EV"},
    {"id": "agg1", "type": "Aggregator"}
  ],
  "flows": [
    {"from": "ev1", "to": "agg1", "type": "energy"}
  ]
}
```

### Parameters CSV Format
```csv
actor_id,parameter,min_value,max_value,special
ev1,invest,3.0,8.0,
ev1,operating,0.5,2.0,
ev1,profit_min,0.0,0.0,constraint
```

## Usage

These files are used by:
- `run_tests.py` - For automated testing
- `main.py` - For demonstration and analysis
- `file_parsers.py` - For creating new example files