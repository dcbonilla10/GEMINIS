# ==========================================================
# Prediction error utilities
# ==========================================================


def percentage_error(predictedValue, observedValue, epsilon=1e-9):
    """
    Compute relative prediction error:

        error = (observed - predicted) / predicted

    Positive error:
        The model underestimated the observed value.

    Negative error:
        The model overestimated the observed value.

    epsilon prevents division by values too close to zero.
    """

    if abs(predictedValue) < epsilon:
        return 0.0

    return (observedValue - predictedValue) / predictedValue


# ==========================================================
# Error vector
# ==========================================================

def calculate_metric_errors(predictedMetrics, observedMetrics, epsilon=1e-9):
    """
    Calculate the percentage prediction error for every
    metric shared by predictedMetrics and observedMetrics.

    Expected structure:

    {
        "WCI": ...,
        "NEC": ...,
        "PUE": ...,
        "GHG": ...,
        ...
    }
    """

    errors = {}

    for metricName in predictedMetrics.keys():

        if metricName not in observedMetrics:
            raise ValueError(f"Metric '{metricName}' was not found "
                             f"in observedMetrics")

        errors[metricName] = percentage_error(predictedValue=predictedMetrics[metricName],

            observedValue=observedMetrics[metricName],

            epsilon=epsilon)

    return errors


# ==========================================================
# Filtered error estimator
# ==========================================================

def update_error_estimate(previousEstimate, currentErrors, alpha=0.30):
    """
    Exponential smoothing of prediction errors.

        estimatedError(t) =
            alpha * currentError(t)
            + (1-alpha) * estimatedError(t-1)

    alpha = 1:
        Only the latest error is used.

    alpha close to 0:
        Stronger smoothing / longer memory.
    """

    if alpha <= 0 or alpha > 1:
        raise ValueError("alpha must be in the range (0, 1]")

    updatedEstimate = {}

    for metricName, currentError in (currentErrors.items()):
        previousError = (previousEstimate.get(metricName, 0.0))

        updatedEstimate[metricName] = (alpha * currentError

                                       + (1.0 - alpha) * previousError)

    return updatedEstimate


# ==========================================================
# Apply correction
# ==========================================================

def apply_error_correction(predictedMetrics, errorEstimate, correctableMetrics=None):
    """
    Correct selected future raw metric predictions using
    the estimated relative prediction error.

    corrected =
        predicted * (1 + estimatedError)

    If correctableMetrics is provided, metrics not included
    in that collection remain unchanged.
    """

    correctedMetrics = {}

    for (metricName, predictedValue) in predictedMetrics.items():

        # --------------------------------------------------
        # Metrics excluded from adaptive correction
        # --------------------------------------------------

        if (correctableMetrics is not None and metricName not in correctableMetrics):
            correctedMetrics[metricName] = predictedValue

            continue

        # --------------------------------------------------
        # Estimated error
        # --------------------------------------------------

        estimatedError = (errorEstimate.get(metricName, 0.0))

        # --------------------------------------------------
        # Correct prediction
        # --------------------------------------------------

        correctedMetrics[metricName] = (predictedValue * (1.0 + estimatedError))

    return correctedMetrics


# ==========================================================
# Utility print
# ==========================================================

def print_error_vector(errors, title="PREDICTION ERRORS"):
    print()
    print("==========================================================")
    print(title)
    print("==========================================================")

    for metricName, error in errors.items():
        percentage = (error * 100)

        print(f"{metricName:<12} "
              f"{percentage:+.4f}%")
