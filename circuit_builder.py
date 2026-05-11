from qiskit import QuantumCircuit


def optimize_gates(gates):
    optimized = []

    for gate in gates:
        if optimized:
            last = optimized[-1]

            if (
                gate["type"] == last["type"]
                and gate["type"] in ["H", "X", "Y", "Z"]
                and gate.get("target") == last.get("target")
            ):
                optimized.pop()
                continue

            if (
                gate["type"] == "CX"
                and last["type"] == "CX"
                and gate["control"] == last["control"]
                and gate["target"] == last["target"]
            ):
                optimized.pop()
                continue

        optimized.append(gate)

    return optimized


def build_circuit(num_qubits, gates, optimize=True, measure=True):
    if optimize:
        gates = optimize_gates(gates)

    qc = QuantumCircuit(num_qubits, num_qubits if measure else 0)

    for gate in gates:
        if gate["type"] == "H":
            qc.h(gate["target"])

        elif gate["type"] == "X":
            qc.x(gate["target"])

        elif gate["type"] == "Y":
            qc.y(gate["target"])

        elif gate["type"] == "Z":
            qc.z(gate["target"])

        elif gate["type"] == "CX":
            qc.cx(gate["control"], gate["target"])

    if measure:
        for i in range(num_qubits):
            qc.measure(i, i)

    return qc, gates


def build_statevector_circuit(num_qubits, gates, optimize=True):
    qc, optimized_gates = build_circuit(
        num_qubits=num_qubits,
        gates=gates,
        optimize=optimize,
        measure=False
    )

    return qc, optimized_gates