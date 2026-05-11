import cv2
import os

os.makedirs("markers", exist_ok=True)

ARUCO_DICT = cv2.aruco.DICT_4X4_50

marker_map = {
    0: "H",
    1: "X",
    2: "Y",
    3: "Z",
    4: "CX_CONTROL",
    5: "CX_TARGET",
}

aruco_dict = cv2.aruco.getPredefinedDictionary(ARUCO_DICT)

for marker_id, name in marker_map.items():
    marker_img = cv2.aruco.generateImageMarker(
        aruco_dict,
        marker_id,
        350
    )

    filename = f"markers/{marker_id}_{name}.png"
    cv2.imwrite(filename, marker_img)
    print("Saved:", filename)

print("\nMarker Mapping:")
for marker_id, name in marker_map.items():
    print(f"ID {marker_id} -> {name}")