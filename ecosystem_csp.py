#!/usr/bin/env python3
"""
Generalized CSP Framework for Ecosystem Viability Analysis

This framework allows you to:
1. Define actor types with constraint patterns
2. Specify network topology (actors and flows)
3. Set parameters for each actor instance
4. Automatically generate and solve CSP constraints

Author: Pontus Svenson
License: MIT
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple, Any, Union
from abc import ABC, abstractmethod
import numpy as np
from scipy.optimize import LinearConstraint, milp
import json
import csv
from pathlib import Path


@dataclass(frozen=True)
class Interval:
    """Parameter interval [lo, hi]"""
    lo: float
    hi: float
    
    def __post_init__(self) -> None:
        if self.lo > self.hi:
            raise ValueError(f"Invalid interval: lo={self.lo} > hi={self.hi}")


@dataclass
class Flow:
    """Represents a value flow between two actors"""
    from_actor: str  # Actor ID
    to_actor: str    # Actor ID  
    flow_type: str   # e.g., "energy", "payment", "service"
    quantity_var: str = ""    # Will be set by CSP generator
    price_var: str = ""       # Will be set by CSP generator
    payment_var: str = ""     # Will be set by CSP generator


class Actor(ABC):
    """Base class for all ecosystem actors"""
    
    def __init__(self, actor_id: str, actor_type: str):
        self.actor_id = actor_id
        self.actor_type = actor_type
        self.parameters: Dict[str, Interval] = {}
        self.profit_min: float = 0.0
        
    @abstractmethod
    def get_variable_names(self) -> List[str]:
        """Return list of variables this actor type needs"""
        pass
        
    @abstractmethod 
    def generate_constraints(self, flows: List[Flow], var_index: Dict[str, int], 
                           n_vars: int) -> List[LinearConstraint]:
        """Generate constraints for this actor given its flows"""
        pass


class EVActor(Actor):
    """Electric Vehicle actor (can provide V2G)"""
    
    def __init__(self, actor_id: str):
        super().__init__(actor_id, "EV")
        
    def get_variable_names(self) -> List[str]:
        return [f"{self.actor_id}_invest", f"{self.actor_id}_operating"]
        
    def generate_constraints(self, flows: List[Flow], var_index: Dict[str, int], 
                           n_vars: int) -> List[LinearConstraint]:
        constraints = []
        
        # Find flows where this actor provides energy
        energy_out = [f for f in flows if f.from_actor == self.actor_id and f.flow_type == "energy"]
        # Find flows where this actor receives payments  
        payment_in = [f for f in flows if f.to_actor == self.actor_id and f.flow_type == "payment"]
        
        # EV profit constraint: payments_received - invest - operating >= profit_min
        A = np.zeros(n_vars, dtype=float)
        
        # Add payment inflows (positive)
        for flow in payment_in:
            if flow.payment_var in var_index:
                A[var_index[flow.payment_var]] = 1.0
                
        # Subtract costs (negative)
        invest_var = f"{self.actor_id}_invest"
        operating_var = f"{self.actor_id}_operating"
        if invest_var in var_index:
            A[var_index[invest_var]] = -1.0
        if operating_var in var_index:
            A[var_index[operating_var]] = -1.0
            
        constraints.append(LinearConstraint(A, lb=self.profit_min, ub=np.inf))
        return constraints


class AggregatorActor(Actor):
    """Aggregator actor (intermediary)"""
    
    def __init__(self, actor_id: str):
        super().__init__(actor_id, "Aggregator")
        
    def get_variable_names(self) -> List[str]:
        return [f"{self.actor_id}_invest", f"{self.actor_id}_operating"]
        
    def generate_constraints(self, flows: List[Flow], var_index: Dict[str, int], 
                           n_vars: int) -> List[LinearConstraint]:
        constraints = []
        
        # Aggregator profit: payments_received - payments_made - invest - operating >= profit_min
        A = np.zeros(n_vars, dtype=float)
        
        # Payment inflows (positive)
        payment_in = [f for f in flows if f.to_actor == self.actor_id and f.flow_type == "payment"]
        for flow in payment_in:
            if flow.payment_var in var_index:
                A[var_index[flow.payment_var]] = 1.0
                
        # Payment outflows (negative) 
        payment_out = [f for f in flows if f.from_actor == self.actor_id and f.flow_type == "payment"]
        for flow in payment_out:
            if flow.payment_var in var_index:
                A[var_index[flow.payment_var]] = -1.0
                
        # Costs (negative)
        invest_var = f"{self.actor_id}_invest"
        operating_var = f"{self.actor_id}_operating"
        if invest_var in var_index:
            A[var_index[invest_var]] = -1.0
        if operating_var in var_index:
            A[var_index[operating_var]] = -1.0
            
        constraints.append(LinearConstraint(A, lb=self.profit_min, ub=np.inf))
        return constraints


class NeedActor(Actor):
    """Demand/Need actor (consumes resources)"""
    
    def __init__(self, actor_id: str):
        super().__init__(actor_id, "Need")
        self.min_quantity: float = 0.0  # Minimum resource requirement
        
    def get_variable_names(self) -> List[str]:
        return [f"{self.actor_id}_invest", f"{self.actor_id}_operating"]
        
    def generate_constraints(self, flows: List[Flow], var_index: Dict[str, int], 
                           n_vars: int) -> List[LinearConstraint]:
        constraints = []
        
        # Demand satisfaction constraint
        energy_in = [f for f in flows if f.to_actor == self.actor_id and f.flow_type == "energy"]
        if energy_in and self.min_quantity > 0:
            A = np.zeros(n_vars, dtype=float)
            for flow in energy_in:
                if flow.quantity_var in var_index:
                    A[var_index[flow.quantity_var]] = 1.0
            constraints.append(LinearConstraint(A, lb=self.min_quantity, ub=np.inf))
        
        # Profit constraint (usually allows losses for demand-side actors)
        A = np.zeros(n_vars, dtype=float)
        
        # Payment outflows (negative)
        payment_out = [f for f in flows if f.from_actor == self.actor_id and f.flow_type == "payment"]
        for flow in payment_out:
            if flow.payment_var in var_index:
                A[var_index[flow.payment_var]] = -1.0
                
        # Costs (negative)
        invest_var = f"{self.actor_id}_invest"
        operating_var = f"{self.actor_id}_operating"
        if invest_var in var_index:
            A[var_index[invest_var]] = -1.0
        if operating_var in var_index:
            A[var_index[operating_var]] = -1.0
            
        constraints.append(LinearConstraint(A, lb=self.profit_min, ub=np.inf))
        return constraints


@dataclass
class EcosystemNetwork:
    """Represents the complete ecosystem network"""
    actors: Dict[str, Actor] = field(default_factory=dict)
    flows: List[Flow] = field(default_factory=list)
    
    def add_actor(self, actor: Actor) -> None:
        """Add an actor to the network"""
        self.actors[actor.actor_id] = actor
        
    def add_flow(self, from_actor: str, to_actor: str, flow_type: str) -> None:
        """Add a flow between actors"""
        if from_actor not in self.actors or to_actor not in self.actors:
            raise ValueError(f"Unknown actor in flow: {from_actor} -> {to_actor}")
        
        flow = Flow(from_actor, to_actor, flow_type)
        self.flows.append(flow)
        
    def get_energy_flows(self) -> List[Flow]:
        """Get all energy/resource flows"""
        return [f for f in self.flows if f.flow_type == "energy"]
        
    def get_payment_flows(self) -> List[Flow]:
        """Get all payment flows""" 
        return [f for f in self.flows if f.flow_type == "payment"]


class EcosystemCSP:
    """Main CSP solver for ecosystem analysis"""
    
    def __init__(self, network: EcosystemNetwork):
        self.network = network
        self.var_index: Dict[str, int] = {}
        self.bounds_lower: np.ndarray = None
        self.bounds_upper: np.ndarray = None
        
    def setup_variables(self) -> None:
        """Create variable index mapping"""
        variables = []
        
        # Add actor-specific variables
        for actor in self.network.actors.values():
            variables.extend(actor.get_variable_names())
            
        # Add flow variables (quantity, price, payment for each flow)
        for i, flow in enumerate(self.network.flows):
            if flow.flow_type == "energy":
                flow.quantity_var = f"q_{flow.from_actor}_{flow.to_actor}_{i}"
                flow.price_var = f"p_{flow.from_actor}_{flow.to_actor}_{i}" 
                flow.payment_var = f"pay_{flow.from_actor}_{flow.to_actor}_{i}"
                variables.extend([flow.quantity_var, flow.price_var, flow.payment_var])
            elif flow.flow_type == "payment":
                flow.payment_var = f"pay_{flow.from_actor}_{flow.to_actor}_{i}"
                variables.append(flow.payment_var)
                
        # Create index mapping
        self.var_index = {var: i for i, var in enumerate(variables)}
        
    def setup_bounds(self) -> None:
        """Set variable bounds from actor parameters"""
        n = len(self.var_index)
        self.bounds_lower = np.full(n, -np.inf, dtype=float)
        self.bounds_upper = np.full(n, np.inf, dtype=float)
        
        # Set actor parameter bounds
        for actor in self.network.actors.values():
            for param_name, interval in actor.parameters.items():
                var_name = f"{actor.actor_id}_{param_name}"
                if var_name in self.var_index:
                    idx = self.var_index[var_name]
                    self.bounds_lower[idx] = interval.lo
                    self.bounds_upper[idx] = interval.hi
                    
        # Set flow bounds (quantities >= 0, payments >= 0)
        for flow in self.network.flows:
            if flow.quantity_var and flow.quantity_var in self.var_index:
                self.bounds_lower[self.var_index[flow.quantity_var]] = 0.0
            if flow.payment_var and flow.payment_var in self.var_index:
                self.bounds_lower[self.var_index[flow.payment_var]] = 0.0
                
    def generate_constraints(self) -> List[LinearConstraint]:
        """Generate all constraints"""
        constraints = []
        n = len(self.var_index)
        
        # Actor constraints
        for actor in self.network.actors.values():
            actor_flows = [f for f in self.network.flows 
                         if f.from_actor == actor.actor_id or f.to_actor == actor.actor_id]
            constraints.extend(actor.generate_constraints(actor_flows, self.var_index, n))
            
        # McCormick constraints for bilinear terms (payment = price * quantity)
        for flow in self.network.flows:
            if flow.flow_type == "energy" and all(var in self.var_index for var in 
                                                [flow.quantity_var, flow.price_var, flow.payment_var]):
                constraints.extend(self._generate_mccormick_constraints(flow))
                
        return constraints
        
    def _generate_mccormick_constraints(self, flow: Flow) -> List[LinearConstraint]:
        """Generate McCormick envelope for payment = price * quantity"""
        constraints = []
        n = len(self.var_index)
        
        q_idx = self.var_index[flow.quantity_var]
        p_idx = self.var_index[flow.price_var]  
        z_idx = self.var_index[flow.payment_var]
        
        q_lo, q_hi = self.bounds_lower[q_idx], self.bounds_upper[q_idx]
        p_lo, p_hi = self.bounds_lower[p_idx], self.bounds_upper[p_idx]
        
        # Validate bounds to avoid NaN/inf issues
        M = 1e6  # Large number for unbounded variables
        if np.isinf(q_lo) or np.isnan(q_lo): q_lo = -M
        if np.isinf(q_hi) or np.isnan(q_hi): q_hi = M
        if np.isinf(p_lo) or np.isnan(p_lo): p_lo = -M  
        if np.isinf(p_hi) or np.isnan(p_hi): p_hi = M
        
        # McCormick envelope constraints: z = p * q
        # z >= p_lo*q + q_lo*p - p_lo*q_lo
        A1 = np.zeros(n)
        A1[z_idx] = 1.0
        A1[q_idx] = -p_lo
        A1[p_idx] = -q_lo
        constraints.append(LinearConstraint(A1, lb=-p_lo * q_lo, ub=np.inf))
        
        # z >= p_hi*q + q_hi*p - p_hi*q_hi  
        A2 = np.zeros(n)
        A2[z_idx] = 1.0
        A2[q_idx] = -p_hi
        A2[p_idx] = -q_hi
        constraints.append(LinearConstraint(A2, lb=-p_hi * q_hi, ub=np.inf))
        
        # z <= p_lo*q + q_hi*p - p_lo*q_hi
        A3 = np.zeros(n)
        A3[z_idx] = 1.0  
        A3[q_idx] = -p_lo
        A3[p_idx] = -q_hi
        constraints.append(LinearConstraint(A3, lb=-np.inf, ub=-p_lo * q_hi))
        
        # z <= p_hi*q + q_lo*p - p_hi*q_lo
        A4 = np.zeros(n)
        A4[z_idx] = 1.0
        A4[q_idx] = -p_hi  
        A4[p_idx] = -q_lo
        constraints.append(LinearConstraint(A4, lb=-np.inf, ub=-p_hi * q_lo))
        
        return constraints
        
    def solve(self) -> Dict[str, Any]:
        """Solve the CSP and return results"""
        self.setup_variables()
        self.setup_bounds()
        constraints = self.generate_constraints()
        
        # Minimal objective (CSP focuses on feasibility)
        c = np.zeros(len(self.var_index), dtype=float)
        
        # Solve
        res = milp(
            c=c,
            constraints=constraints, 
            bounds=(self.bounds_lower, self.bounds_upper),
            integrality=np.zeros(len(self.var_index), dtype=int),
            options={"disp": False}
        )
        
        # Interpret results
        if res.status == 0:
            status = "FEASIBLE"
            solution = {var: float(res.x[idx]) for var, idx in self.var_index.items()}
        elif res.status == 2:
            status = "INFEASIBLE"
            solution = {}
        else:
            status = f"SOLVER_ERROR_{res.status}"
            solution = {}
            
        return {
            "status": status,
            "solution": solution,
            "objective_value": float(res.fun) if res.x is not None else float('nan')
        }


# Factory functions for common actor types
def create_actor(actor_type: str, actor_id: str) -> Actor:
    """Factory function to create actors by type"""
    actor_types = {
        "EV": EVActor,
        "Aggregator": AggregatorActor, 
        "Need": NeedActor
    }
    
    if actor_type not in actor_types:
        raise ValueError(f"Unknown actor type: {actor_type}")
        
    return actor_types[actor_type](actor_id)


if __name__ == "__main__":
    # Example usage - recreate original UC1 scenario
    network = EcosystemNetwork()
    
    # Add actors
    ev = create_actor("EV", "ev1")
    ev.parameters = {
        "invest": Interval(3.0, 8.0),
        "operating": Interval(0.5, 2.0)
    }
    
    agg = create_actor("Aggregator", "agg1") 
    agg.parameters = {
        "invest": Interval(1.0, 5.0),
        "operating": Interval(0.2, 1.2)
    }
    
    need = create_actor("Need", "need1")
    need.parameters = {
        "invest": Interval(0.0, 2.0),
        "operating": Interval(0.0, 1.0)
    }
    need.min_quantity = 8.0  # Minimum energy requirement
    need.profit_min = -1e18  # Allow losses
    
    network.add_actor(ev)
    network.add_actor(agg)  
    network.add_actor(need)
    
    # Add flows
    network.add_flow("ev1", "agg1", "energy")     # EV provides energy to aggregator
    network.add_flow("agg1", "need1", "energy")   # Aggregator provides energy to need
    network.add_flow("need1", "agg1", "payment")  # Need pays aggregator
    network.add_flow("agg1", "ev1", "payment")    # Aggregator pays EV
    
    # Solve
    csp = EcosystemCSP(network)
    result = csp.solve()
    
    print(f"Ecosystem Status: {result['status']}")
    if result['status'] == "FEASIBLE":
        print("✅ Ecosystem is viable!")
        print("Key solution variables:")
        for var, val in result['solution'].items():
            if not var.startswith("pay_"):  # Skip payment variables for brevity
                print(f"  {var}: {val:.3f}")
    else:
        print("❌ Ecosystem not viable")