import json
import os
import requests


def convert_to_qamposer_format(num_qubits, gates, shots=1000, profile_type="ideal"):
    qamposer_gates = []

    for position, gate in enumerate(gates):
        if gate["type"] in ["H", "X", "Y", "Z"]:
            qamposer_gates.append({
                "type": gate["type"],
                "qubit": gate["target"],
                "position": position
            })

        elif gate["type"] == "CX":
            qamposer_gates.append({
                "type": "CNOT",
                "control": gate["control"],
                "target": gate["target"],
                "position": position
            })

    return {
        "qubits": num_qubits,
        "gates": qamposer_gates,
        "shots": shots,
        "profile": {
            "type": profile_type
        }
    }


def save_qamposer_payload(num_qubits, gates, shots=1000, profile_type="ideal"):
    os.makedirs("outputs", exist_ok=True)

    payload = convert_to_qamposer_format(
        num_qubits=num_qubits,
        gates=gates,
        shots=shots,
        profile_type=profile_type
    )

    path = "outputs/qamposer_payload.json"

    with open(path, "w") as f:
        json.dump(payload, f, indent=4)

    return payload, path


def send_to_qamposer_backend(payload, backend_url="http://localhost:8080"):
    response = requests.post(
        f"{backend_url}/api/circuit/simulate",
        json=payload,
        timeout=30
    )

    response.raise_for_status()
    return response.json()