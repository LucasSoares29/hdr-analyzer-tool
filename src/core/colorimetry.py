"""Constantes colorimétricas (D65, Rec.2020, Rec.709, Display P3) e matrizes de conversão."""

import numpy as np

REC2020_LUMA = np.array([0.2627, 0.6780, 0.0593], dtype=np.float64)

D65_WHITE = (0.3127, 0.3290)
PRIMARIES_REC2020 = ((0.708, 0.292), (0.170, 0.797), (0.131, 0.046))
PRIMARIES_REC709 = ((0.640, 0.330), (0.300, 0.600), (0.150, 0.060))
PRIMARIES_P3 = ((0.680, 0.320), (0.265, 0.690), (0.150, 0.060))

# Locus espectral CIE 1931 simplificado (380nm -> 700nm) para o mini mapa da legenda
CIE_LOCUS_XY = (
    (0.1741, 0.0050), (0.1738, 0.0049), (0.1726, 0.0048), (0.1669, 0.0086),
    (0.1557, 0.0226), (0.1387, 0.0572), (0.1141, 0.1262), (0.0843, 0.2336),
    (0.0522, 0.3828), (0.0268, 0.5475), (0.0139, 0.6902), (0.0226, 0.7850),
    (0.0687, 0.8226), (0.1315, 0.8160), (0.2007, 0.7826), (0.2747, 0.7179),
    (0.3483, 0.6416), (0.4224, 0.5655), (0.4930, 0.4993), (0.5566, 0.4400),
    (0.6125, 0.3866), (0.6589, 0.3401), (0.6915, 0.3083), (0.7123, 0.2877),
    (0.7234, 0.2766), (0.7299, 0.2701), (0.7334, 0.2666), (0.7347, 0.2653),
)


def _xy_to_XYZ(x: float, y: float) -> np.ndarray:
    return np.array([x / y, 1.0, (1.0 - x - y) / y], dtype=np.float64)


def build_rgb_to_xyz_matrix(primaries, white=D65_WHITE) -> np.ndarray:
    """Deriva matriz 3x3 linear RGB -> CIE XYZ (D65) a partir das primárias."""
    xr, yr = primaries[0]
    xg, yg = primaries[1]
    xb, yb = primaries[2]
    xw, yw = white

    m = np.column_stack([
        _xy_to_XYZ(xr, yr),
        _xy_to_XYZ(xg, yg),
        _xy_to_XYZ(xb, yb),
    ])
    w_xyz = _xy_to_XYZ(xw, yw)
    scale = np.linalg.solve(m, w_xyz)
    return m * scale


MAT_709_TO_XYZ = build_rgb_to_xyz_matrix(PRIMARIES_REC709)
MAT_2020_TO_XYZ = build_rgb_to_xyz_matrix(PRIMARIES_REC2020)
MAT_XYZ_TO_709 = np.linalg.inv(MAT_709_TO_XYZ)
MAT_XYZ_TO_2020 = np.linalg.inv(MAT_2020_TO_XYZ)
MAT_XYZ_TO_P3 = np.linalg.inv(build_rgb_to_xyz_matrix(PRIMARIES_P3))

MAT_709_TO_2020 = MAT_XYZ_TO_2020 @ MAT_709_TO_XYZ
MAT_2020_TO_709 = MAT_XYZ_TO_709 @ MAT_2020_TO_XYZ
MAT_2020_TO_P3 = MAT_XYZ_TO_P3 @ MAT_2020_TO_XYZ