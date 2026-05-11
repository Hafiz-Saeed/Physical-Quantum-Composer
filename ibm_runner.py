from qiskit import transpile
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler


def save_ibm_account(token):
    QiskitRuntimeService.save_account(
        channel="ibm_quantum_platform",
        token=token,
        overwrite=True
    )


def run_on_ibm_hardware(qc, shots=1000, backend_name=None):
    service = QiskitRuntimeService(channel="ibm_quantum_platform")

    if backend_name:
        backend = service.backend(backend_name)
    else:
        backend = service.least_busy(
            operational=True,
            simulator=False,
            min_num_qubits=qc.num_qubits
        )

    transpiled_qc = transpile(qc, backend)

    sampler = Sampler(mode=backend)
    job = sampler.run([transpiled_qc], shots=shots)

    print("IBM Backend:", backend.name)
    print("IBM Job ID:", job.job_id())
    print("Waiting for IBM hardware result...")

    result = job.result()

    try:
        counts = result[0].data.c.get_counts()
    except Exception:
        counts = None

    return {
        "backend": backend.name,
        "job_id": job.job_id(),
        "result": result,
        "counts": counts
    }