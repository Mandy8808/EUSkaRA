"""SYSTEM OF DIFFERENTIAL EQUATIONS FOR THE MULTIFREQUENCY CASE"""
import numpy as np


# SYSTEM EQUATIONS FOR THE MULTIFREQUENCY CASE APPLIED IN THE SHOOTING METHODOLOGY
def system(r, yV, arg):
    r"""
    System of equations (52) for one scalar field. Note that we used the Ansatz:
        \sigma = r^\gamma \sigma, with \gamma = 0 (multi-frequency, Lineal, Circular), \gamma = 1 (radial)
    in order to incorporated the radial case.

    Variables:
        yV = [p0, p1, u0, u1]  # System components
        arg = [sumpComp, LambT, gamma]  # System parameters

    Returns:
        [f0, f1, f2, f3]

    The referred equations can be found at https://arxiv.org/pdf/2412.06901
    """

    # Ensure yV has exactly four elements
    if len(yV) != 4:
        raise ValueError("yV must contain exactly four elements: [p0, p1, u0, u1]")

    p0, p1, u0, u1 = yV
    sumpComp, LambT, gamma = arg

    # Validate parameters
    if sumpComp < 0:
        raise ValueError("sumpComp cannot be negative.")

    # Evaluate the system based on r
    if r > 0:
        f0 = p1
        f1 = LambT*sumpComp*p0*r**(2*gamma) - 2*(1 + gamma)*p1/r - u0*p0
        f2 = u1
        f3 = -r**(2*gamma)*sumpComp - 2*u1/r
    elif r == 0:
        f0 = p1
        f1 = (LambT*sumpComp*p0*r**(2*gamma) - u0*p0)/(2*gamma + 3)
        f2 = u1
        f3 = -r**(2*gamma)*sumpComp/3
    else:
        raise ValueError("r cannot be negative in this context.")

    return [f0, f1, f2, f3]

def systemMultifrequency(r, yV, arg):
    r"""
    Full System of equations (52), with the Ansatz
    \sigma = r^\gamma \sigma, with \gamma = 0 (multi-frequency, Lineal, Circular), \gamma = 1 (radial)
    in order to incorporated the radial case.

    Parameters:
        r   : float - Radial coordinate
        yV  : array - System components of size [4 * numFields]
        arg : tuple - (numFields, LambT, gamma)

    Returns:
        Array of derivatives for each component

    The referred equations can be found at https://arxiv.org/pdf/2412.06901
    """

    if len(arg) == 1:
        gamma = 0
        numFields = int(len(yV)/4)
        LambT, = arg
    elif len(arg) == 2:
        numFields = int(len(yV)/4)
        LambT, gamma = arg
    else:
        numFields, LambT, gamma = arg

    # Checking that for multifrequency case, gamma must be zero
    if numFields != 1 and gamma != 0:
        raise ValueError("gamma must be exactly zero for the multifrequency case.")

    # Ensuring yV has the correct number of elements
    if len(yV) != 4 * numFields:
        raise ValueError("yV must have exactly %d elements." % (4 * numFields))

    # Compute the sum of squared components
    sumpComp = np.sum(yV[:2*numFields:2]**2)

    # Preallocate result array
    valores = np.zeros(4 * numFields)

    # Compute derivatives for each component
    arg_Componente = [sumpComp, LambT, gamma]
    for componente in range(0, 2*numFields, 2):
        p0, p1 = yV[componente], yV[componente+1]
        u0, u1 = yV[2*numFields + componente], yV[2*numFields + componente+1]
        yV_Componente = [p0, p1, u0, u1]
        f0, f1, f2, f3 = system(r, yV_Componente, arg_Componente)
        valores[componente], valores[componente+1] = f0, f1
        valores[2*numFields + componente], valores[2*numFields + componente+1] = f2, f3

    return valores


def MatrizDXDu(r, yV, arg, info=False):
    """Jacobian of the regular radial right-hand side in interleaved order."""
    y = np.asarray(yV)
    n = len(y) // 4
    if n < 1 or y.shape != (4*n,):
        raise ValueError("Expected a radial state with 4 entries per component")
    coupling = arg[-2] if len(arg) > 1 else arg[0]
    gamma = arg[-1] if len(arg) > 1 else 0
    f = y[:2*n:2]
    u = y[2*n::2]
    weight = r**(2*gamma)
    matrix = np.zeros((4*n, 4*n))
    matrix[::2, 1::2] = np.eye(2*n)
    source = coupling * weight * (2*np.outer(f, f) + (f @ f)*np.eye(n))
    matrix[1:2*n:2, :2*n:2] = source - np.diag(u)
    matrix[1:2*n:2, 2*n::2] = -np.diag(f)
    matrix[2*n+1::2, :2*n:2] = -2 * weight * f
    if r == 0:
        matrix[1:2*n:2] /= 3 + 2*gamma
        matrix[2*n+1::2] /= 3
    else:
        matrix[1:2*n:2, 1:2*n:2] = -2*(1+gamma)/r * np.eye(n)
        matrix[2*n+1::2, 2*n+1::2] = -2/r * np.eye(n)
    if info:
        print(matrix)
    return matrix


def systemMultFreqTot(r, yVT, arg):
    """Integrate C fields plus one sensitivity block per central potential.

    The first 4*C variables use systemMultifrequency order. Each following
    block is the derivative of that state with respect to one u_i(0).
    The original three-component layout therefore still has 48 entries.
    """
    state = np.asarray(yVT)
    n = int((np.sqrt(1 + state.size) - 1) / 2)
    if n < 1 or state.shape != (4*n*(n+1),):
        raise ValueError("Expected 4*C*(C+1) physical and sensitivity entries")
    y = state[:4*n]
    derivatives = systemMultifrequency(r, y, arg)
    sensitivities = state[4*n:].reshape(n, 4*n)
    return np.concatenate((derivatives, (sensitivities @ MatrizDXDu(r, y, arg).T).ravel()))


def _check_integration(sol, end):
    """Reject truncated and nonfinite IVPs before using any boundary value."""
    if (not sol.success or len(sol.t) == 0 or sol.t[-1] != end
            or not np.isfinite(sol.y).all()):
        last = sol.t[-1] if len(sol.t) else None
        raise RuntimeError(f"Invalid integration to r={end}, last r={last}. {sol.message}")


__all__ = ['system', 'systemMultifrequency', 'systemMultFreqTot', 'MatrizDXDu']
