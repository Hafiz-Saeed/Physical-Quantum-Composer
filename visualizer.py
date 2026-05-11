import os
import matplotlib.pyplot as plt
from qiskit.visualization import plot_bloch_multivector


def save_circuit_image(qc, path="outputs/circuit.png"):
    os.makedirs("outputs", exist_ok=True)

    fig = qc.draw("mpl")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)

    return path


def save_bloch_image(statevector, path="outputs/bloch_sphere.png"):
    os.makedirs("outputs", exist_ok=True)

    fig = plot_bloch_multivector(statevector)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)

    return path


def save_statevector_text(statevector, path="outputs/statevector.txt"):
    os.makedirs("outputs", exist_ok=True)

    with open(path, "w") as f:
        f.write(str(statevector))

    return path


def print_gate_table(gates):
    print("-" * 60)
    print(f"{'Step':<8}{'Gate':<12}{'Qubit Information'}")
    print("-" * 60)

    for i, gate in enumerate(gates, start=1):
        if gate["type"] == "CX":
            info = f"control=q{gate['control']}, target=q{gate['target']}"
        else:
            info = f"target=q{gate['target']}"

        print(f"{i:<8}{gate['type']:<12}{info}")

    print("-" * 60)