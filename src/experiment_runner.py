import csv
import time
from pathlib import Path

from data_loader import load_bouman_instance
from paper8_ig_sa import paper8_ig_sa
from improved_algorithm import hybrid_ig_sa
from evaluator import evaluate_solution

INSTANCE_BY_NODE_COUNT = {
    5: "data/singlecenter/singlecenter-1-n5.txt",
    7: "data/singlecenter/singlecenter-21-n7.txt",
    10: "data/singlecenter/singlecenter-51-n10.txt",
    20: "data/singlecenter/singlecenter-61-n20.txt",
    50: "data/singlecenter/singlecenter-71-n50.txt",
    100: "data/singlecenter/singlecenter-100-n100.txt",
    250: "data/singlecenter/singlecenter-1-n250.txt",
}

TIME_LIMITS = {
    5: 5,
    7: 5,
    10: 10,
    20: 30,
    50: 60,
    100: 120,
    250: 300,
}

def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if not rows:
        return

    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nCSV saved to: {path}")

COLUMNS = [
    ("Instance", "instance", "<20"),
    ("Node_Count", "nodes", ">5"),
    ("Algorithm", "algorithm", "<10"),
    ("Best_Makespan", "makespan", ">14"),
    ("Penalized_Obj", "penalized_obj", ">14"),
    ("Is_Feasible", "feasible", "^11"),
    ("Battery_Viol", "battery_viol", ">12"),
    ("Runtime", "runtime", ">8"),
    ("Improv_%", "improvement", ">8"),
]

def format_row(row_dict):
    cells = []
    for header, key, fmt_spec in COLUMNS:
        value = row_dict.get(key, "")
        if isinstance(value, float):
            formatted = f"{value:.4f}"
        elif isinstance(value, bool):
            formatted = "✓" if value else "✗"
        else:
            formatted = str(value)
        cells.append(f"{formatted:{fmt_spec}}")
    return "| " + " | ".join(cells) + " |"

def print_markdown_table(rows):
    header_cells = []
    separator_cells = []
    for header, key, fmt_spec in COLUMNS:
        width = int(fmt_spec[1:])
        header_cells.append(f"{header:^{width}}")
        separator_cells.append("-" * width)

    print()
    print("| " + " | ".join(header_cells) + " |")
    print("| " + " | ".join(separator_cells) + " |")

    for row in rows:
        print(format_row(row))

    print()

def run_benchmark():
    all_rows = []
    csv_rows = []
    summary_rows = []

    print("=" * 70)
    print("  TDTL Truck-Drone Benchmark — Bouman Singlecenter")
    print("=" * 70)

    for node_count, instance_path in INSTANCE_BY_NODE_COUNT.items():
        instance = load_bouman_instance(Path(instance_path))
        time_limit = TIME_LIMITS.get(node_count, 30)

        print(f"\n── n={node_count} ({instance.name}) ──")
        print(f"   truck_speed={instance.truck_speed}, "
              f"drone_speed={instance.drone_speed}, "
              f"Q={instance.battery_capacity:.4f}")

        NUM_RUNS = 1
        
        b_makespans, h_makespans = [], []
        b_runtimes, h_runtimes = [], []
        b_feasible_count = 0
        h_feasible_count = 0

        for run in range(NUM_RUNS):
            b_start = time.time()
            _, b_res, _ = paper8_ig_sa(
                instance,
                max_iterations=999999,
                initial_temperature=500.0,
                cooling_rate=0.995,
                time_limit_seconds=time_limit
            )
            b_rt = time.time() - b_start
            
            b_makespans.append(b_res["makespan"])
            b_runtimes.append(b_rt)
            if b_res["feasible"]:
                b_feasible_count += 1

            h_start = time.time()
            _, h_res, _ = hybrid_ig_sa(
                instance,
                max_iterations=999999,
                initial_temperature=500.0,
                base_cooling_rate=0.995,
                stagnation_limit=50,
                time_limit_seconds=time_limit
            )
            h_rt = time.time() - h_start
            
            h_makespans.append(h_res["makespan"])
            h_runtimes.append(h_rt)
            if h_res["feasible"]:
                h_feasible_count += 1
                
            print(f"      Run {run + 1}/{NUM_RUNS} completed (Baseline RT: {b_rt:.2f}s, Hybrid RT: {h_rt:.2f}s)")

        b_ms = sum(b_makespans) / NUM_RUNS
        h_ms = sum(h_makespans) / NUM_RUNS
        baseline_runtime = sum(b_runtimes) / NUM_RUNS
        hybrid_runtime = sum(h_runtimes) / NUM_RUNS
        
        baseline_result = {
            "feasible": b_feasible_count == NUM_RUNS,
            "penalized_objective": b_res["penalized_objective"],
            "total_battery_violation": b_res["total_battery_violation"]
        }
        hybrid_result = {
            "feasible": h_feasible_count == NUM_RUNS,
            "penalized_objective": h_res["penalized_objective"],
            "total_battery_violation": h_res["total_battery_violation"]
        }

        improvement = (
            ((b_ms - h_ms) / b_ms) * 100
            if b_ms > 0 else 0.0
        )

        baseline_row = {
            "instance": instance.name,
            "nodes": node_count,
            "algorithm": "Baseline",
            "makespan": b_ms,
            "penalized_obj": baseline_result["penalized_objective"],
            "feasible": baseline_result["feasible"],
            "battery_viol": baseline_result["total_battery_violation"],
            "runtime": baseline_runtime,
            "improvement": 0.0,
        }

        hybrid_row = {
            "instance": instance.name,
            "nodes": node_count,
            "algorithm": "Hybrid",
            "makespan": h_ms,
            "penalized_obj": hybrid_result["penalized_objective"],
            "feasible": hybrid_result["feasible"],
            "battery_viol": hybrid_result["total_battery_violation"],
            "runtime": hybrid_runtime,
            "improvement": improvement,
        }

        all_rows.append(baseline_row)
        all_rows.append(hybrid_row)

        csv_rows.append({
            "Instance": instance.name,
            "Node_Count": node_count,
            "Algorithm": "Baseline",
            "Best_Makespan": b_ms,
            "Penalized_Objective": baseline_result["penalized_objective"],
            "Is_Feasible": baseline_result["feasible"],
            "Battery_Violation": baseline_result["total_battery_violation"],
            "Runtime": round(baseline_runtime, 4),
            "Improvement_%": 0.0,
        })
        csv_rows.append({
            "Instance": instance.name,
            "Node_Count": node_count,
            "Algorithm": "Hybrid",
            "Best_Makespan": h_ms,
            "Penalized_Objective": hybrid_result["penalized_objective"],
            "Is_Feasible": hybrid_result["feasible"],
            "Battery_Violation": hybrid_result["total_battery_violation"],
            "Runtime": round(hybrid_runtime, 4),
            "Improvement_%": round(improvement, 4),
        })
        
        summary_rows.append({
            "nodes": node_count,
            "avg_baseline_makespan": b_ms,
            "avg_hybrid_makespan": h_ms,
            "avg_improvement_percent": improvement,
            "avg_baseline_runtime": baseline_runtime,
            "avg_hybrid_runtime": hybrid_runtime
        })

        print(f"   Baseline  makespan={b_ms:.4f}  "
              f"feasible={baseline_result['feasible']}")
        print(f"   Hybrid    makespan={h_ms:.4f}  "
              f"feasible={hybrid_result['feasible']}  "
              f"improvement={improvement:.2f}%")

    print("\n" + "=" * 70)
    print("  RESULTS")
    print("=" * 70)
    print_markdown_table(all_rows)

    write_csv("results/experiment_results.csv", csv_rows)
    write_csv("results/multi_run_summary.csv", summary_rows)

    print("Benchmark completed.")

if __name__ == "__main__":
    run_benchmark()