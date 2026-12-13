# Kalman covariance prediction and the Joseph update

> Type: reference
> Status: current
> Updated: 2026-12-13
> Tags: kalman-filter, covariance, state-estimation, linear-algebra

Derive the linear Kalman covariance equations from $e=x-\hat x$. An uncorrelated process-noise term gives $P^-=FP^+F^\mathsf{T}+Q$. The measurement correction gives the Joseph form, which also applies to a fixed nonoptimal gain under the stated noise assumptions.

## Prediction covariance

Write the current estimation error as $e_k^+=x_k-\hat x_k^+$. The physical model advances the state by $x_{k+1}=F x_k+w_k$, while the estimator advances its guess by $\hat x_{k+1}^-=F\hat x_k^+$. It doesn't know the particular draw of $w_k$. Subtract the two equations:

$$
e_{k+1}^-=F e_k^+ + w_k.
$$

This is the essential step. For a fixed matrix $F$, centering a random vector and then multiplying by $F$ is the same as multiplying first and then centering. So the covariance of $Fe$ is $F\operatorname{Cov}(e)F^\mathsf{T}$. Geometrically, $F$ can turn, stretch, or flatten the old uncertainty. The process-noise covariance $Q$ is the additional uncertainty the model couldn't predict. If $w_k$ and $e_k^+$ are uncorrelated,

$$
P_{k+1}^-=F P_k^+F^\mathsf{T}+Q.
$$

The $FPF^\mathsf{T}$ on the left page was right for the linear transform alone. The $+Q$ belongs to the noisy model on the right page.

## Measurement correction

At measurement time, let $y=Hx+v$, with measurement-noise covariance $R$. The **innovation** $y-H\hat x^-$ is the difference between the actual reading and its prior prediction. It contains two things: the part of the prior state error that the sensor sees, $He^-$, and the sensor noise $v$. The gain $K$ says how much of that innovation to put into the state estimate:

$$
\hat x^+=\hat x^-+K(y-H\hat x^-).
$$

Instead of multiplying that whole expression by its transpose, subtract it from $x$:

$$
e^+=e^- -K(He^-+v)=(I-KH)e^- -Kv.
$$

There are just two terms. The first is the prior error left after using the measurement. The second is the measurement noise that gets into the estimate because the filter trusted the reading. With a fixed gain and measurement noise uncorrelated with the prior error, the mixed covariance terms vanish. What remains is the **Joseph form**:

$$
P^+=(I-KH)P^-(I-KH)^\mathsf{T}+KRK^\mathsf{T}.
$$

Notice why the minus sign on $Kv$ doesn't survive in its covariance: it is multiplied by a second minus sign. Zero mean alone would not make the cross terms vanish. If prior error and measurement noise are correlated, those terms have to be kept. None of the covariance algebra above requires Gaussian noise; it requires finite second moments and the stated lack of correlation.

## Scalar example

Suppose the prior variance is $4$, the sensor directly measures the state ($H=1$), and its noise variance is $1$. For a scalar gain $k$, the corrected variance is

$$
P^+(k)=4(1-k)^2+k^2.
$$

At $k=0$, we ignore the sensor and keep variance $4$. At $k=1$, we use the sensor reading alone, with variance $1$. The minimum is at $k=4/5$, where $0.16$ of variance comes from the old error and $0.64$ comes from the sensor. The result is $0.80$, lower than either input alone.

This also shows why the familiar short expression $(I-KH)P^-$ needs care. It agrees with the Joseph form in exact arithmetic for the Kalman gain, but not for an arbitrary gain. If we chose $k=1/2$ in this example, the short expression would give $2$; the actual error variance would be $1.25$. The Joseph form also keeps the answer expressed as the sum of two positive-semidefinite terms, rather than hiding the measurement-noise term in a subtraction.

*Further reading: [Kalman’s original filtering paper](https://cs-www.cs.yale.edu/homes/yry/readings/general/Kalman1960.pdf) develops filtering around the covariance of the estimation error.*
