from qiskit import transpile
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error, ReadoutError
from scipy.spatial.distance import jensenshannon


def run_ideal(qc, shots=1000):
    simulator = AerSimulator()
    tqc = transpile(qc, simulator)
    result = simulator.run(tqc, shots=shots).result()
    return result.get_counts()


def create_noise_model():
    noise_model = NoiseModel()

    one_qubit_error = depolarizing_error(0.01, 1)
    two_qubit_error = depolarizing_error(0.03, 2)

    noise_model.add_all_qubit_quantum_error(
        one_qubit_error,
        ["h", "x", "y", "z"]
    )

    noise_model.add_all_qubit_quantum_error(
        two_qubit_error,
        ["cx"]
    )

    readout_error = ReadoutError([
        [0.97, 0.03],
        [0.04, 0.96]
    ])

    noise_model.add_all_qubit_readout_error(readout_error)

    return noise_model


def run_noisy(qc, shots=1000):
    noise_model = create_noise_model()
    simulator = AerSimulator(noise_model=noise_model)

    tqc = transpile(qc, simulator)
    result = simulator.run(tqc, shots=shots).result()

    return result.get_counts()


def estimate_fidelity(ideal_counts, noisy_counts):
    keys = sorted(set(ideal_counts.keys()) | set(noisy_counts.keys()))

    ideal_total = sum(ideal_counts.values())
    noisy_total = sum(noisy_counts.values())

    p = [ideal_counts.get(k, 0) / ideal_total for k in keys]
    q = [noisy_counts.get(k, 0) / noisy_total for k in keys]

    distance = jensenshannon(p, q)
    fidelity = max(0, 1 - distance)

    return {
        "fidelity": round(fidelity * 100, 2),
        "error": round((1 - fidelity) * 100, 2)
    }


def get_statevector(qc_without_measurement):
    state = Statevector.from_instruction(qc_without_measurement)
    return state