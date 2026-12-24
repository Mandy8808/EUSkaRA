"""Spectral operators implementation.
Details in https://arxiv.org/pdf/2512.04376
"""

import numpy as np
from .chebyshev import chevQuant

def backgroundOper(datFunc, util, lamV, alp, info=False):
   """Computes the background operators:
   Sigma0, Ueff, TrianJInv, Rmatriz, D2i_chev, r_dis_inner, lamStar
   """

   J, Nptos, rMax = util
   fsN, fuN = datFunc
   ln, ls = lamV
   lamStar = abs(ln + alp**2 * ls) or 1
   r, second, radial, inverse = _radial_operators(J, Nptos, rMax, info=info)
   sigma = [np.diag(fs(r)) for fs in fsN]
   effective = [np.diag(fu(r)) - J * (J + 1) * radial for fu in fuN]
   if info:
      print("Dimensions of the matrices Sigma0 and Ueff:", sigma[0].shape, effective[0].shape)
   return sigma, effective, inverse, radial, second, r, lamStar


def _radial_operators(J, points, r_max, *, gravity=True, info=False):
    """Interior Dirichlet grid, D², r⁻² and optional J-pole Green matrix."""
    radii, derivative, _ = chevQuant([J, points, r_max], info=info)
    r = radii[1:-1]
    # Differentiate on the full grid before removing both endpoints.
    second = (derivative @ derivative)[1:-1, 1:-1] / (r_max / 2.)**2
    radial = np.diag(1 / r**2)
    inverse = None
    if gravity:
        poisson = second - J * (J + 1) * radial
        inverse = np.linalg.inv(poisson)
        if info:
            print("Checking the inverse of D2:", np.allclose(poisson @ inverse, np.eye(r.size)))
    return r, second, radial, inverse
