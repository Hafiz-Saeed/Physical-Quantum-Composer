import cv2
import numpy as np


ARUCO_DICT = cv2.aruco.DICT_4X4_50

MARKER_GATE_MAP = {
    0: "H",
    1: "X",
    2: "Y",
    3: "Z",
    4: "CX_CONTROL",
    5: "CX_TARGET",
}


def get_aruco_detector():
    aruco_dict = cv2.aruco.getPredefinedDictionary(ARUCO_DICT)
    parameters = cv2.aruco.DetectorParameters()
    detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
    return detector


def detect_markers(frame):
    detector = get_aruco_detector()
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    corners, ids, _ = detector.detectMarkers(gray)

    detections = []

    if ids is None:
        return detections, frame

    ids = ids.flatten()

    for marker_corner, marker_id in zip(corners, ids):
        marker_id = int(marker_id)

        if marker_id not in MARKER_GATE_MAP:
            continue

        pts = marker_corner.reshape((4, 2))

        cx = int(np.mean(pts[:, 0]))
        cy = int(np.mean(pts[:, 1]))

        gate = MARKER_GATE_MAP[marker_id]

        detections.append({
            "id": marker_id,
            "gate": gate,
            "x": cx,
            "y": cy
        })

        cv2.polylines(
            frame,
            [pts.astype(int)],
            True,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"{gate}",
            (cx - 40, cy - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

    return detections, frame


def assign_qubits(detections, num_qubits):
    if not detections:
        return []

    sorted_detections = sorted(detections, key=lambda d: d["y"])

    ys = [d["y"] for d in sorted_detections]

    min_y = min(ys)
    max_y = max(ys)

    padding = 40
    row_centers = np.linspace(
        min_y - padding,
        max_y + padding,
        num_qubits
    )

    assigned = []

    for d in detections:
        qubit = int(
            np.argmin([abs(d["y"] - row_y) for row_y in row_centers])
        )

        new_d = d.copy()
        new_d["qubit"] = qubit
        assigned.append(new_d)

    return assigned


def pair_cnot_controls_targets(detections, x_tolerance=150):
    controls = [d for d in detections if d["gate"] == "CX_CONTROL"]
    targets = [d for d in detections if d["gate"] == "CX_TARGET"]

    cnots = []
    used_targets = set()

    for control in controls:
        best_target = None
        best_distance = float("inf")

        for i, target in enumerate(targets):
            if i in used_targets:
                continue

            distance = abs(control["x"] - target["x"])

            if distance < best_distance and distance <= x_tolerance:
                best_distance = distance
                best_target = (i, target)

        if best_target:
            i, target = best_target
            used_targets.add(i)

            cnots.append({
                "type": "CX",
                "control": control["qubit"],
                "target": target["qubit"],
                "x": int((control["x"] + target["x"]) / 2)
            })

    return cnots


def build_gate_list(detections, num_qubits):
    assigned = assign_qubits(detections, num_qubits)

    single_gates = []

    for d in assigned:
        if d["gate"] in ["H", "X", "Y", "Z"]:
            single_gates.append({
                "type": d["gate"],
                "target": d["qubit"],
                "x": d["x"]
            })

    cnots = pair_cnot_controls_targets(assigned)

    gates = single_gates + cnots
    gates = sorted(gates, key=lambda g: g["x"])

    return gates, assigned