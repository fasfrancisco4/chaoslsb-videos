import pickle, sys
m = pickle.load(open(sys.argv[1], 'rb')); NB = m['NB']
surv = sum(1 for t in m['down_t'] if t is None)
Y = (1.0, 0.82, 0.30); MINT = (0.62, 1.0, 0.86); WH = (1, 1, 1); PINK = (1.0, 0.55, 0.65)
m['texts'] = dict(slow=(float(sys.argv[2]), 1.8), surv=19.6, pops=[
    (0.0, 2.6, 'SWING 1 · 1 TON', 190, 82, Y),
    (5.3, 8.0, 'SWING 2 · 10 TONS', 190, 82, Y),
    (8.3, 10.6, 'STILL STANDING…', 300, 70, MINT),
    (10.8, 13.4, 'FINAL SWING · 100 TONS', 190, 82, PINK),
    (12.2, 15.0, 'WILL ANY BLOCK SURVIVE?', 300, 74, WH),
    (19.8, 23.9, f'{surv} BLOCKS SURVIVED!', 210, 92, Y),
    (20.3, 23.9, f'out of {NB}', 310, 60, WH),
])
pickle.dump(m, open(sys.argv[1], 'wb')); print('survivors', surv)
