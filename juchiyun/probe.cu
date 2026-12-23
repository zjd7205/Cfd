// Compile-only probe for a pointwise FP64 correction. No host code or launch.
extern "C" __global__ void correct(double *u, const double *grad_p,
                                   double dt, int n) {
    const int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) u[i] -= dt * grad_p[i];
}
