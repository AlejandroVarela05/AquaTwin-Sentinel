"""Cálculos hidráulicos independientes de EPANET (para verificar el motor, no para sustituirlo).

Todas las funciones trabajan en SI internamente: Q en m3/s, D en m, H en m, P en W.
Las conversiones explícitas evitan el error típico de mezclar L/s y m3/h.
"""
from __future__ import annotations

import math

import numpy as np

G = 9.81  # m/s2
RHO = 1000.0  # kg/m3 (base de las curvas del fabricante)
NU = 1.0e-6  # m2/s, agua a 20 °C (viscosidad relativa 1 en EPANET)


# --- conversiones -------------------------------------------------------------------------
def ls_to_m3s(q_ls: float) -> float:
    return q_ls / 1000.0


def ls_to_m3h(q_ls: float) -> float:
    """1 L/s = 3,6 m3/h."""
    return q_ls * 3.6


def m3h_to_ls(q_m3h: float) -> float:
    return q_m3h / 3.6


# --- tubería ------------------------------------------------------------------------------
def velocity(q_m3s: float, d_m: float) -> float:
    """Velocidad media en tubo circular lleno: v = 4Q / (pi D^2)  [m/s]."""
    return 4.0 * q_m3s / (math.pi * d_m ** 2)


def reynolds(v: float, d_m: float, nu: float = NU) -> float:
    return abs(v) * d_m / nu


def friction_factor(re: float, eps_m: float, d_m: float) -> float:
    """Factor de fricción de Darcy.

    Laminar (Re < 2000): f = 64/Re. Turbulento: Swamee-Jain, la misma aproximación explícita de
    Colebrook-White que usa EPANET 2.2. En transición EPANET interpola con un polinomio cúbico; aquí
    usamos Swamee-Jain también, y lo documentamos como fuente de pequeñas discrepancias.
    """
    if re < 1e-9:
        return 0.0
    if re < 2000:
        return 64.0 / re
    return 0.25 / math.log10(eps_m / (3.7 * d_m) + 5.74 / re ** 0.9) ** 2


def headloss_pipe(q_m3s: float, length_m: float, d_m: float, eps_mm: float, k_minor: float = 0.0) -> float:
    """Pérdida de carga [m] = f L/D v²/2g (fricción) + K v²/2g (singulares)."""
    v = velocity(q_m3s, d_m)
    hv = v * v / (2 * G)
    f = friction_factor(reynolds(v, d_m), eps_mm / 1000.0, d_m)
    return f * length_m / d_m * hv + k_minor * hv


# --- bomba --------------------------------------------------------------------------------
def pump_head(q_ls: float, curve_q: np.ndarray, curve_h: np.ndarray, speed: float = 1.0, head_factor: float = 1.0) -> float:
    """Altura de la bomba por interpolación lineal de la curva del fabricante (como EPANET con curvas
    multipunto). ``speed`` aplica leyes de afinidad (Q ~ n, H ~ n²); ``head_factor`` representa desgaste."""
    q_ref = q_ls / speed
    h = float(np.interp(q_ref, curve_q, curve_h, right=-1e9))
    return h * speed ** 2 * head_factor


def pump_efficiency(q_ls: float, eta_max: float, q_bep: float, speed: float = 1.0) -> float:
    """Rendimiento hidráulico parabólico eta(Q) = eta_max (2x - x²), x = Q/(Qbep·n)."""
    x = q_ls / (q_bep * speed)
    return max(0.0, eta_max * (2 * x - x * x))


def hydraulic_power_w(q_ls: float, h_m: float) -> float:
    """P_h = rho g Q H  [W]."""
    return RHO * G * ls_to_m3s(q_ls) * h_m


def electric_power_kw(q_ls: float, h_m: float, eta_pump: float, eta_motor: float, eta_vfd: float = 1.0) -> float:
    """Potencia eléctrica absorbida [kW] = P_h / (eta_bomba · eta_motor · eta_variador)."""
    eta = eta_pump * eta_motor * eta_vfd
    return 0.0 if eta <= 0 else hydraulic_power_w(q_ls, h_m) / eta / 1000.0


def energy_kwh(power_kw: np.ndarray, dt_h: float) -> float:
    """kWh = ∫ P dt (regla del rectángulo con el paso de EPS)."""
    return float(np.sum(power_kw) * dt_h)


# --- emisor (tobera del tobogán) ------------------------------------------------------------
def emitter_coefficient(q_ls: float, p_m: float, exponent: float = 0.5) -> float:
    """C tal que q = C p^n  [(L/s)/m^n]."""
    return q_ls / p_m ** exponent


def emitter_flow(c: float, p_m: float, exponent: float = 0.5) -> float:
    return c * max(p_m, 0.0) ** exponent


def orifice_emitter_coefficient(area_m2: float, cd: float = 0.6) -> float:
    """Fuga por orificio: q = Cd A sqrt(2 g p) -> C [(L/s)/m^0,5] = 1000 Cd A sqrt(2g)."""
    return 1000.0 * cd * area_m2 * math.sqrt(2 * G)
