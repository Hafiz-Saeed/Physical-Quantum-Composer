import os
import cv2
import time

from qamposer_adapter import save_qamposer_payload, send_to_qamposer_backend
from ibm_runner import run_on_ibm_hardware
from detector_aruco import detect_markers, build_gate_list
from circuit_builder import build_circuit, build_statevector_circuit
from simulator import run_ideal, run_noisy, estimate_fidelity, get_statevector
from visualizer import (
    save_circuit_image,
    save_bloch_image,
    save_statevector_text,
    print_gate_table
)


def gates_signature(gates):
    return str(gates)


def process_and_simulate(frame, num_qubits=2, shots=1000, simulation_mode="local"):
    detections, annotated = detect_markers(frame)

    if not detections:
        print("\nNo markers detected.")
        return annotated

    gates, assigned = build_gate_list(detections, num_qubits)

    print("\nStep 1: Detected markers")
    for d in assigned:
        print(d)

    print("\nStep 2: Parsed quantum operations")
    print_gate_table(gates)

    measured_qc, optimized_gates = build_circuit(
        num_qubits=num_qubits,
        gates=gates,
        optimize=True,
        measure=True
    )

    state_qc, _ = build_statevector_circuit(
        num_qubits=num_qubits,
        gates=gates,
        optimize=True
    )

    print("\nStep 3: Optimized operations")
    print_gate_table(optimized_gates)

    print("\nStep 3.5: Exporting to Qamposer-compatible backend format")

    qamposer_payload, qamposer_path = save_qamposer_payload(
        num_qubits=num_qubits,
        gates=optimized_gates,
        shots=shots,
        profile_type="ideal"
    )

    print("Qamposer payload saved:", qamposer_path)
    print(qamposer_payload)

    use_qamposer = input("\nSend to Qamposer backend? 1=yes, 2=no: ")

    if use_qamposer == "1":
        try:
            qamposer_result = send_to_qamposer_backend(qamposer_payload)

            print("\nQamposer Backend Result:")
            print(qamposer_result)

            with open("outputs/qamposer_backend_result.json", "w") as f:
                import json
                json.dump(qamposer_result, f, indent=4)

            print("Qamposer backend result saved: outputs/qamposer_backend_result.json")

        except Exception as e:
            print("Could not reach Qamposer backend.")
            print("Make sure qamposer-backend is running on http://localhost:8080")
            print(e)
    print("\nStep 4: Generated OpenQASM")
    try:
        print(measured_qc.qasm())
    except Exception:
        from qiskit import qasm2
        print(qasm2.dumps(measured_qc))

    print("\nStep 5: Saving circuit visualization")
    circuit_path = save_circuit_image(measured_qc)
    print("Circuit saved:", circuit_path)

    print("\nStep 6: Statevector")
    statevector = get_statevector(state_qc)
    print(statevector)

    state_path = save_statevector_text(statevector)
    print("Statevector saved:", state_path)

    print("\nStep 7: Bloch sphere visualization")
    bloch_path = save_bloch_image(statevector)
    print("Bloch sphere saved:", bloch_path)

    print("\nStep 8: Ideal simulation")
    ideal_counts = run_ideal(measured_qc, shots)
    print(ideal_counts)

    print("\nStep 9: Noisy simulation")
    noisy_counts = run_noisy(measured_qc, shots)
    print(noisy_counts)

    print("\nStep 10: Fidelity / Error estimation")
    fidelity = estimate_fidelity(ideal_counts, noisy_counts)
    print(f"Fidelity: {fidelity['fidelity']}%")
    print(f"Error: {fidelity['error']}%")

    if simulation_mode == "ibm":
        print("\nStep 11: Running on real IBM Quantum hardware")

        try:
            ibm_result = run_on_ibm_hardware(measured_qc, shots=shots)

            print("IBM Backend:", ibm_result["backend"])
            print("IBM Job ID:", ibm_result["job_id"])
            print("IBM Raw Result:")
            print(ibm_result["result"])
            print("IBM Counts:")
            print(ibm_result.get("counts"))

            with open("outputs/ibm_result.txt", "w") as f:
                f.write(f"Backend: {ibm_result['backend']}\n")
                f.write(f"Job ID: {ibm_result['job_id']}\n")
                f.write(str(ibm_result["result"]))
                f.write(f"\nCounts: {ibm_result.get('counts')}\n")

            print("IBM result saved: outputs/ibm_result.txt")

        except Exception as e:
            print("IBM hardware execution failed:")
            print(e)
            print("Local simulation results are still valid.")

    return annotated


def draw_live_info(frame, detections, gates, assigned):
    y = 35

    cv2.putText(
        frame,
        f"Markers detected: {len(detections)}",
        (20, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2
    )

    y += 35

    cv2.putText(
        frame,
        "Live parsed circuit:",
        (20, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 255),
        2
    )

    y += 35

    for i, gate in enumerate(gates, start=1):
        if gate["type"] == "CX":
            text = f"{i}. CX q{gate['control']} -> q{gate['target']}"
        else:
            text = f"{i}. {gate['type']}(q{gate['target']})"

        cv2.putText(
            frame,
            text,
            (20, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 0),
            2
        )

        y += 30

    y += 20

    cv2.putText(
        frame,
        "Press S = simulate/save | ESC = exit",
        (20, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2
    )

    return frame


def run_live_webcam():
    os.makedirs("outputs", exist_ok=True)

    num_qubits = int(input("Number of qubits: "))
    shots = int(input("Shots: "))

    print("\nSimulation mode:")
    print("1. Local simulator")
    print("2. IBM Quantum hardware")

    mode_choice = input("Choose simulation mode: ")

    if mode_choice == "2":
        simulation_mode = "ibm"
    else:
        simulation_mode = "local"

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Camera not detected.")
        return

    print("\nReal-time detection started.")
    print("Move markers physically in front of the webcam.")
    print("Press S to simulate current circuit.")
    print("Press ESC to exit.")

    last_signature = None
    last_print_time = 0

    while True:
        ret, frame = cap.read()
        original_frame = frame.copy()

        if not ret:
            print("Could not read webcam.")
            break

        frame = cv2.resize(frame, (1280, 720))

        detections, annotated = detect_markers(frame)
        gates, assigned = build_gate_list(detections, num_qubits)

        current_signature = gates_signature(gates)

        if (
            current_signature != last_signature
            and time.time() - last_print_time > 1.0
        ):
            print("\nLive circuit updated:")
            print_gate_table(gates)
            last_signature = current_signature
            last_print_time = time.time()

        annotated = draw_live_info(
            annotated,
            detections,
            gates,
            assigned
        )

        cv2.imshow("Physical Quantum Circuit Composer - Live Detection", annotated)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("s") or key == ord("S"):
            image_path = "outputs/live_capture.png"
            cv2.imwrite(image_path, original_frame)
            print("\nCaptured current live circuit:", image_path)
            annotated = process_and_simulate(original_frame, num_qubits, shots, simulation_mode)
            cv2.imwrite("outputs/live_annotated.png", annotated)
            print("Annotated image saved: outputs/live_annotated.png")



        elif key == 27:
            break

    cap.release()
    cv2.destroyAllWindows()


def run_from_image():
    image_path = input("Enter image path: ")
    num_qubits = int(input("Number of qubits: "))
    shots = int(input("Shots: "))

    print("\nSimulation mode:")
    print("1. Local simulator")
    print("2. IBM Quantum hardware")

    mode_choice = input("Choose simulation mode: ")

    if mode_choice == "2":
        simulation_mode = "ibm"
    else:
        simulation_mode = "local"

    frame = cv2.imread(image_path)

    if frame is None:
        print("Image not found.")
        return

    annotated = process_and_simulate(frame, num_qubits, shots, simulation_mode)

    cv2.imwrite("outputs/annotated_detection.png", annotated)
    print("Annotated image saved: outputs/annotated_detection.png")


if __name__ == "__main__":
    os.makedirs("outputs", exist_ok=True)

    print("Physical Quantum Circuit Composer")
    print("1. Use image file")
    print("2. Real-time webcam detection")

    choice = input("Choose option: ")

    if choice == "1":
        run_from_image()
    else:
        run_live_webcam()