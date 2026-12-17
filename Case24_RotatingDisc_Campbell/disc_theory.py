# -*- coding: utf-8 -*-
"""
L24 hand solutions (independent of Abaqus), numpy only, so this file runs in plain Python 3 and in Abaqus Python.

1. In-plane stresses of a thin rotating annular disc (plane stress), general solution
      u(r) = C1 r + C2 / r - (1 - nu^2) rho w^2 r^3 / (8 E)
   (satisfies dsr/dr + (sr - st)/r + rho w^2 r = 0; checked symbolically 16 Dec, residual 0).
   - FREE bore and rim (sr(a) = sr(b) = 0): identical to the Timoshenko & Goodier form
        sr = (3+nu)/8 rho w^2 (a^2 + b^2 - a^2 b^2 / r^2 - r^2)
        st = (3+nu)/8 rho w^2 (a^2 + b^2 + a^2 b^2 / r^2 - (1+3nu)/(3+nu) r^2)    (checked symbolically, difference 0)
   - CLAMPED bore (u(a) = 0), free rim (sr(b) = 0): C1, C2 from a 2 x 2 solve.
2. Transverse (out-of-plane) natural frequencies of the spinning disc in the ROTATING frame, Kirchhoff plate with the
   in-plane prestress of 1 (clamped bore) - Rayleigh-Ritz, w = W(r) cos(n theta),
   W = sum c_k xi^2 L_k(2 xi - 1) (shifted Legendre), xi = (r - a)/(b - a)  (W(a) = W'(a) = 0, clamped at the hub; rim free).
      K = D int[(W'' + W'/r - n^2 W/r^2)^2 - 2(1-nu)(W''(W'/r - n^2 W/r^2) - n^2 ((W/r)')^2)] r dr
          + t int[sr W'^2 + st n^2 W^2 / r^2] r dr                   (stress stiffening)
      M = rho t int W^2 r dr
   Transverse motion is parallel to the spin axis, so there is no spin softening for these modes.
   Seen from the fixed (stationary) frame a mode with n nodal diameters splits into a forward and a backward
   travelling wave: f = f_rot +/- n * rpm / 60. The backward wave stands still (f = 0) when f_rot = n * rpm / 60:
   that is the CRITICAL SPEED of mode n (the classical disc / circular-saw critical speed).
Units: mm, N, MPa, tonne/mm^3, s.
"""
from __future__ import print_function
import math
import numpy as np


def coeffs(a, b, E, nu, rho, w, bore='free'):
    k = (1.0 - nu ** 2) * rho * w ** 2 / (8.0 * E)
    f = E / (1.0 - nu ** 2)
    # sr(r) = f[(1+nu) C1 - (1-nu) C2 / r^2 - (3+nu) k r^2]
    def sr_row(r):
        return [f * (1 + nu), -f * (1 - nu) / r ** 2], f * (3 + nu) * k * r ** 2
    rb, cb = sr_row(b)
    if bore == 'free':
        ra, ca = sr_row(a)
        A = np.array([ra, rb]); y = np.array([ca, cb])
    else:                                    # clamped: u(a) = C1 a + C2 / a - k a^3 = 0
        A = np.array([[a, 1.0 / a], rb]); y = np.array([k * a ** 3, cb])
    C1, C2 = np.linalg.solve(A, y)
    return C1, C2, k, f


def disc_stress(r, a, b, E, nu, rho, w, bore='free'):
    """radial and hoop stress (MPa) and radial displacement (mm) at radius r (array)."""
    C1, C2, k, f = coeffs(a, b, E, nu, rho, w, bore)
    r = np.asarray(r, float)
    u = C1 * r + C2 / r - k * r ** 3
    du = C1 - C2 / r ** 2 - 3 * k * r ** 2
    return f * (du + nu * u / r), f * (u / r + nu * du), u


def timoshenko_free(r, a, b, nu, rho, w):
    r = np.asarray(r, float)
    c = (3 + nu) / 8.0 * rho * w ** 2
    return (c * (a * a + b * b - a * a * b * b / r ** 2 - r * r),
            c * (a * a + b * b + a * a * b * b / r ** 2 - (1 + 3 * nu) / (3 + nu) * r * r))


def ritz_freqs(n, rpm, a, b, t, E, nu, rho, nterm=12, ngauss=200):
    """rotating-frame transverse natural frequencies (Hz) of the hub-clamped disc for n nodal diameters."""
    w = rpm * 2.0 * math.pi / 60.0
    D = E * t ** 3 / (12.0 * (1.0 - nu ** 2))
    xg, wg = np.polynomial.legendre.leggauss(ngauss)
    L = b - a
    r = a + (xg + 1.0) * L / 2.0
    wr = wg * L / 2.0
    xi = (r - a) / L
    sr, st, _ = disc_stress(r, a, b, E, nu, rho, w, 'clamped')
    # basis W_j = xi^2 L_j(2 xi - 1) (shifted Legendre times xi^2: clamped at the hub, well conditioned)
    sg = 2.0 * xi - 1.0
    P = np.zeros((nterm, len(r))); P1 = np.zeros_like(P); P2 = np.zeros_like(P)
    for j in range(nterm):
        c = np.zeros(j + 1); c[j] = 1.0
        Lj = np.polynomial.legendre.legval(sg, c)
        dLj = 2.0 * np.polynomial.legendre.legval(sg, np.polynomial.legendre.legder(c, 1)) if j >= 1 else 0.0 * sg
        d2Lj = 4.0 * np.polynomial.legendre.legval(sg, np.polynomial.legendre.legder(c, 2)) if j >= 2 else 0.0 * sg
        P[j] = xi ** 2 * Lj
        P1[j] = (2 * xi * Lj + xi ** 2 * dLj) / L
        P2[j] = (2 * Lj + 4 * xi * dLj + xi ** 2 * d2Lj) / L ** 2
    n2 = float(n * n)
    lap = P2 + P1 / r - n2 * P / r ** 2              # W'' + W'/r - n^2 W / r^2
    q = P1 / r - n2 * P / r ** 2                      # W'/r - n^2 W / r^2
    dWr = P1 / r - P / r ** 2                         # (W/r)'
    wt = wr * r
    K = D * ((lap * wt) @ lap.T - (1 - nu) * ((P2 * wt) @ q.T + (q * wt) @ P2.T) + 2 * (1 - nu) * n2 * (dWr * wt) @ dWr.T)
    K += t * ((P1 * sr * wt) @ P1.T + n2 * (P * st / r ** 2 * wt) @ P.T)
    M = rho * t * (P * wt) @ P.T
    Lc = np.linalg.cholesky(M)
    Li = np.linalg.inv(Lc)
    ev = np.linalg.eigvalsh(Li @ K @ Li.T)
    ev = np.sort(ev[ev > 0])
    return np.sqrt(ev) / (2 * math.pi)


if __name__ == '__main__':
    a, b, t, E, nu, rho = 50.0, 250.0, 4.0, 210000.0, 0.3, 7.85e-9
    for n in range(0, 7):
        print(n, ['%.1f' % f for f in ritz_freqs(n, 0, a, b, t, E, nu, rho)[:3]])
