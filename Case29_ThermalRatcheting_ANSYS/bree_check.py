# -*- coding: utf-8 -*-
"""Own solver (Python) for a thin tube with constant pressure and a repeated temperature difference through the wall.
No hardening. Two models: 'bree' = only hoop stress (the assumption behind the classic Bree diagram), 'tube' = hoop + axial stress, von Mises, closed ends.
X = pressure hoop stress / yield, Y = E alpha dT / (2 (1-nu)) / yield."""
import numpy as np
E, NU, SY = 200000., .3, 250.


def ret(s, t):                                                   # stress return: s hoop, t axial (trial)
    a, b = E/3/(1-NU), E/(1+NU); p, q = s+t, s-t; f = lambda g: p*p/6/(1+a*g)**2 + q*q/2/(1+b*g)**2 - 2/3*SY**2; g = np.zeros_like(s); on = f(g) > 0
    for _ in range(30): df = -2*a*p*p/6/(1+a*g)**3 - 2*b*q*q/2/(1+b*g)**3; g = np.where(on, np.maximum(0, g - f(g)/np.where(df == 0, -1, df)), 0)
    p, q = p/(1+a*g), q/(1+b*g); return (p+q)/2, (p-q)/2


def run(X, Y, model='tube', cyc=60, ns=12, n=80):
    X, Y = np.asarray(X, float)[:, None], np.asarray(Y, float)[:, None]; m = len(X); z = (np.arange(n)+.5)/n*2-1; D = E/(1-NU**2); C = np.array([[D, D*NU], [D*NU, D]])
    s, t = np.zeros((m, n)), np.zeros((m, n)); e = np.zeros((m, 2)); eth0 = np.zeros((m, 1)); hist = [e.copy()]
    path = [(k/4, 0) for k in range(1, 5)] + [(1, k/ns) for c in range(cyc) for k in list(range(1, ns+1)) + list(range(ns-1, -1, -1))]; last = None
    for i, (p, h) in enumerate(path):
        th = h*Y*z[None]*SY*(1-NU)/E; dth = th - (last if last is not None else 0); last = th; de = np.zeros((m, 2)); N = p*X[:, 0]*SY
        def st(de):
            if model == 'bree': a = np.clip(s + E*de[:, :1] - E/(1-NU)*dth, -SY, SY); return a, 0*a
            a, b = de[:, :1]-dth, de[:, 1:]-dth; return ret(s + D*(a+NU*b), t + D*(b+NU*a))
        for it in range(200):
            a, b = st(de); r = np.stack([N-a.mean(1), N/2-b.mean(1)], 1)
            if model == 'bree':
                if abs(r[:, 0]).max() < 1e-6*SY: break
                w = np.maximum((abs(a) < SY-1e-9).mean(1), 1/n); de[:, 0] += r[:, 0]/E/w; continue
            if abs(r).max() < 1e-6*SY: break
            h_ = 1e-9; J = np.zeros((m, 2, 2))
            for k in (0, 1): d2 = de.copy(); d2[:, k] += h_; a2, b2 = st(d2); J[:, 0, k] = (a2-a).mean(1)/h_; J[:, 1, k] = (b2-b).mean(1)/h_
            J += np.eye(2)*E*1e-4; st_ = np.linalg.solve(J, r[:, :, None])[:, :, 0]; de += np.clip(st_, -3e-3, 3e-3)
        else: bad = abs(r).max(1); print('no balance at', i, bad.max()) if i % 50 == 0 else None
        s, t = a, b; e = e + de
        if i >= 3 and (i-3) % (2*ns) == 0: hist.append(e.copy())
    return np.array(hist)                                        # strain at the end of each cycle (cold, pressure on)


if __name__ == '__main__':
    import time; t0 = time.time()
    P = [(.3, 1.5), (.3, 3.0), (.3, 3.6), (.6, 1.4), (.6, 1.8), (.8, .7), (.8, 1.0), (.5, 1.9), (.5, 2.1)]; X, Y = np.array(P).T
    for m in ('bree', 'tube'):
        h = run(X, Y, m, 40); d = (h[-1]-h[-2])[:, 0]*1e6
        for p, q in zip(P, d): print(m, p, 'hoop strain per cycle %.2f e-6' % q, '| limit Y %.2f' % (1/p[0] if p[0] < .5 else 4*(1-p[0])))
    print(time.time()-t0)
