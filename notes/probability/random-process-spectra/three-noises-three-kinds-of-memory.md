# Three noises, three kinds of memory

> Type: reference
> Status: current
> Updated: 2026-12-12
> Tags: probability, time-series, power-spectra, estimation

White noise jitters, a random walk wanders, and a Gauss–Markov process can do a convincing impression of a random walk until you watch it long enough. My notebook put those three traces next to their spectra. The useful question is what you can see in one view that you might miss in the other.

![Six panels compare a time trace and a frequency plot for each process. White noise has a flat spectrum, the random walk rises toward zero frequency, and Gauss–Markov levels off below its corner.](three-noises.svg)

All three rows use independent Gaussian innovations across time, with mean zero and the same variance $q$. Within each trial, I use the same innovation sequence for all three models where their definitions allow. That makes it easier to see what the update rule does. It does **not** match their output variances.

## The time view: what carries over?

**White noise** is a fresh draw each sample: $X_k=\varepsilon_k$. Its variance is $q$, and its covariance is zero at all nonzero lags.

**A random walk** keeps every kick: $X_k=X_{k-1}+\varepsilon_k$. Starting at $X_0=0$, its variance is $kq$. The increments are stationary, but the levels aren't. Sample Brownian motion every $\Delta t$ and you get this model with $q=D\Delta t$, where $D$ is variance accumulated per unit time.

**First-order Gauss–Markov** keeps a fraction of each kick: $X_k=\phi X_{k-1}+\varepsilon_k$, with $0<\phi<1$. A displacement decays by $\phi^m$ in the conditional mean after $m$ steps. With stationary initialization,

$$
\operatorname{Var}(X_k)=\frac{q}{1-\phi^2},
\qquad
\operatorname{Cov}(X_k,X_{k+m})=\frac{q}{1-\phi^2}\phi^{|m|}.
$$

Writing $\phi=e^{-\Delta t/\tau}$ gives a memory time $\tau$: a displacement retains $1/e$ of its value after one $\tau$. This is the sampled stationary Ornstein–Uhlenbeck model when the innovation variance and stationary variance are related as above.

## The frequency view: where does the power go?

Use frequency $f$ in cycles per sample and a two-sided power spectral density (PSD) on $[-1/2,1/2]$. The plots show only the positive bins of that convention, without doubling them. For a stationary process the integral over the full interval gives its variance. See [MIT's notes on power spectral density](https://ocw.mit.edu/courses/6-011-introduction-to-communication-control-and-signal-processing-spring-2010/8075041184d566103ce7c3f69afc5e75_MIT6_011S10_chap10.pdf#page=4).

Shifting a sequence by one sample multiplies its Fourier transform by $e^{-2\pi i f}$. Apply that to the Gauss–Markov update: the filter from the white innovations to $X$ has gain $1/(1-\phi e^{-2\pi i f})$. Squaring its magnitude gives the PSD:

$$
S_{\rm white}(f)=q,
\qquad
S_{\rm GM}(f)=\frac{q}{(1-\phi)^2+4\phi\sin^2(\pi f)}.
$$

For Gauss–Markov, the first denominator term sets the low-frequency plateau. The second gives an approximate $1/f^2$ rolloff **between** the corner and Nyquist, where it dominates and $\sin(\pi f)\approx\pi f$. The corner is where those two terms are equal, so the spectrum is half its zero-frequency value. In the example, $\phi=e^{-1/12}$ gives a corner at $0.01327$ cycles/sample, or a period of about 75 samples. The *memory time* is 12 samples; the *period at the corner* is about $2\pi$ times longer.

### Why the random-walk curve is labeled differently

Setting $\phi=1$ in the gain describes a formal integrator. It predicts a $1/f^2$ shape near zero, but the integral diverges: it cannot be the stationary PSD of a process whose variance grows with time. You can still take the FFT of a particular record and plot its periodogram.

For the exact finite-record experiment here, use $N$ samples, a rectangular window, and $P(f_j)=|\operatorname{DFT}(X)_j|^2/N$ at $f_j=j/N$. For a walk starting at zero immediately before the record, the expected nonzero-bin periodogram is

$$
\mathbb E[P(f_j)]=\frac{2q}{4\sin^2(\pi f_j)},\qquad j\ne 0.
$$

The factor of two is a boundary effect of this estimator, not a one-sided PSD conversion. For a quick derivation let $z=e^{-2\pi i j/N}$ and index the innovations from $r=0$. The contribution of innovation $r$ to the DFT is $(z^r-1)/(1-z)$. Independence gives a sum of squared coefficients, and at a nonzero Fourier bin $\sum_{r=0}^{N-1}|z^r-1|^2=2N$. Different windowing or detrending changes the expected periodogram. A first difference, by contrast, recovers the white innovations exactly.

## What the plots tell you

A short trace can make the walk and Gauss–Markov look alike. A long enough record can resolve the Gauss–Markov plateau. If the record is too short, the lowest accessible frequency may sit above the corner, so a sloping spectrum alone is weak evidence for a walk. In an estimation model, that's the practical distinction: a walk keeps accumulating uncertainty, while a stationary Gauss–Markov state has a persistence timescale and a finite long-run variance.

**Reproduce:** From the repository root, run `python notes/probability/random-process-spectra/plot_spectra.py`. Verified with NumPy 2.3.5 and Matplotlib 3.10.8. The script uses a fixed seed, $q=1$, and 384 independent records of 4,096 samples each. Dots show selected Fourier bins from the ensemble-averaged periodograms, with DC omitted; the left column shows the first 192 samples of one paired draw. It also checks the exact finite-walk curve directly against the covariance matrix for three record lengths.
