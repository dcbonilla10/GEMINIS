# GEMINIS — IoT Infrastructure Sustainability Simulation Framework

**GEMINIS** (Green Evaluation Methodology for IoT and Network Infrastructure Sustainability) is a Python-based, model-driven framework for evaluating and managing sustainability in heterogeneous Internet of Things (IoT) infrastructures. It was developed as part of doctoral research on sustainability and scalability in IoT-based Smart Campus environments.

This repository contains the simulation models, sustainability assessment procedures, operational control algorithms, and experimental scenarios used to investigate how infrastructure configuration and service demand influence sustainability performance and resource utilization.

## Purpose

The code supports three main activities:

1. **Infrastructure modeling:** Represent heterogeneous IoT deployments through devices, functional modules, shared infrastructure, operational configurations, and capacity constraints.
2. **Sustainability assessment:** Calculate environmental and resource-utilization indicators, normalize them, and combine them into a configurable Global Sustainability Index (GSI).
3. **Operational evaluation and control:** Compare unchanged operation, demand-based policies, Model Predictive Control (MPC), and Multi-Armed Bandit (MAB) strategies under module-specific service requirements and infrastructure constraints.

The simulator enables controlled and reproducible comparisons between configurations. It is a research simulation environment; its outputs depend on the specified device parameters and modeling assumptions and should not be interpreted as direct measurements from a production deployment.

## Main components

### Infrastructure simulation

The infrastructure model represents device types and instances with attributes such as power bounds, fabrication water, expected lifetime, recyclability, data generation, network throughput, computing capacity, memory, and storage.

Devices are organized into functional **modules**, each associated with an IoT service and an hourly demand profile. The model supports sensing devices, network equipment, and computing/system devices, including shared infrastructure. Operational configurations include sampling interval (SR), transmission interval (TR), and operational state (OS: `active`, `idle`, `sleep`, or `off`).

The core implementation includes the `DeviceType`, `ModuleDevice`, `Module`, and `System` classes.

### Sustainability indicators

GEMINIS evaluates the following indicators:

| Indicator | Description |
| --- | --- |
| WCI | Water Consumption Index |
| NEC | Network Energy Consumption |
| PUE | Power Usage Effectiveness |
| GHG | Greenhouse Gas Emissions |
| EW | Electronic Waste |
| EDE | Electronic Disposal Effectiveness |
| ICU_cpu | CPU Infrastructure Capacity Utilization |
| ICU_mem | Memory Infrastructure Capacity Utilization |
| ICU_stor | Storage Infrastructure Capacity Utilization |
| ICU_net | Network Infrastructure Capacity Utilization |

Raw values are preserved for interpretation, and normalized values are combined into the **Global Sustainability Index (GSI)** using configurable metric weights. The GSI is a preference-dependent assessment: a higher value indicates more favorable performance under the selected weights and normalization functions.

### Control and experimental evaluation

The repository includes experiments comparing:

- **Without control:** Device settings are maintained throughout the simulation.
- **Demand-based control:** Operational profiles are selected according to module demand.
- **MPC:** Candidate module-level configurations are evaluated using a predictive infrastructure model, the GSI objective, and QoS/capacity constraints. Search-reduction mechanisms include beam-search variants for larger configuration spaces.
- **MAB:** A learning-based controller selects among admissible configurations using values learned during a training phase.

The available experiments include a **laboratory-scale scenario** and an extended **building-scale scenario**. Evaluation conditions include data-retention operation, fixed storage occupancy, and energy disturbances where specified by the experiment.

## Code organization

The main implementation is organized around the following components (consult the repository tree for the complete experiment-specific files):

- `Deployment/` — Infrastructure and device models (`DeviceType`, `ModuleDevice`, `Module`, `System`).
- `MPC/` — Control-action definitions, QoS and capacity evaluation, prediction utilities, and MPC optimization algorithms.
- `Experiments/` — Scenario configurations and experimental comparison scripts, including laboratory and building evaluations.
- MAB-related implementations and result-processing scripts — Learning-based control and experimental analysis where included in the repository.

## Reproducing experiments

1. Clone or download this repository.
2. Set up a Python environment with the dependencies imported by the experiment script you intend to run. Use the repository's dependency specification if one is provided.
3. Review the infrastructure setup, device parameters, metric weights, demand profiles, controller settings, simulation duration, and storage policy for the selected experiment.
4. Run the corresponding experiment script **from the repository root** so local package imports resolve correctly.
5. Analyze the generated per-step results and summary outputs. To compare methods, ensure that the scenarios use the same initial conditions, disturbances, and evaluation period.

Exact script entry points and optional dependencies vary by experiment. Refer to the corresponding script and its configuration before execution; no single entry point is assumed for all studies.

## Interpretation and limitations

GEMINIS estimates sustainability indicators through configurable models, including approximations for device energy use, lifetime degradation, fabrication-water allocation, and resource demand. Controller results are conditional on these assumptions. In particular:

- QoS is represented through module demand requirements and modeled service levels; this is distinct from measuring end-to-end application QoS in a live deployment.
- Metric normalization and GSI weights encode evaluation preferences and influence controller decisions.
- Simulation results and computational costs depend on scenario size, action-space design, and the selected search or learning method.

For scientific comparisons, raw indicator values should be reported alongside the GSI to explain changes across sustainability dimensions.

## Research context

This code supports the doctoral research on **GEMINIS: Green Evaluation Methodology for IoT and Network Infrastructure Sustainability**, including the simulation and evaluation of sustainability-aware operation in heterogeneous IoT infrastructures. The corresponding thesis describes the framework's mathematical formulation, assumptions, scenarios, experimental protocol, and results.

When referencing this implementation in academic work, cite the associated thesis or publications and identify the repository version or commit used to produce the results.

## Repository information

**Implementation language:** Python  
**Intended use:** Academic research, simulation, comparative evaluation, and reproducibility of GEMINIS experiments.

For a reproducible archival release, include the exact dependency versions, relevant input configurations, a stable commit or release identifier, and the applicable software license in this repository.
