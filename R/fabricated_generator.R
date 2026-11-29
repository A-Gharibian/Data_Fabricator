# SPDX-License-Identifier: MIT
# Offline synthetic-feature generator: six numeric feature types, plus a
# categorical column generator. Base R only.
# R draws with Mersenne-Twister and numpy with PCG64, so a seed gives other numbers
# here than in the Python version.

# A constant column scales to 0, as with sklearn's MinMaxScaler.
.min_max_scale <- function(x) {
  span <- max(x) - min(x)
  if (span == 0) return(x - min(x))
  (x - min(x)) / span
}

#' Generates a synthetic dataset driven by a configuration list.
#'
#' @param n_samples Rows to generate, 1 or more.
#' @param output_file CSV file to write, or NULL to write nothing.
#' @param seed Random seed, a whole number from 0 to .Machine$integer.max.
#' @param config_dict Nested list with the same keys as the Python configuration,
#'   e.g. from jsonlite::read_json().
#' @return A data.frame with row names starting at 1000.
generate_synthetic_data <- function(n_samples = 2048L,
                                    output_file = "synthetic_features_scaled.csv",
                                    seed = 42L,
                                    config_dict = NULL) {
  `%||%` <- function(x, y) if (is.null(x)) y else x
  flag <- function(x) isTRUE(as.logical(x))

  if (!is.numeric(n_samples) || length(n_samples) != 1L || is.na(n_samples) ||
      n_samples < 1 || n_samples %% 1 != 0)
    stop("'n_samples' must be a whole number, 1 or more.")
  if (!is.numeric(seed) || length(seed) != 1L || is.na(seed) || seed < 0 ||
      seed %% 1 != 0 || seed > .Machine$integer.max)
    stop("'seed' must be a whole number from 0 to ", .Machine$integer.max, ".")
  if (is.null(config_dict)) config_dict <- list()

  message(sprintf("Generating synthetic data (Seed: %s)...", seed))
  # Deterministic per seed; the caller's RNG kind and state are restored on exit.
  old_kind <- RNGkind()
  old_seed <- get0(".Random.seed", envir = globalenv(), inherits = FALSE)
  on.exit({
    suppressWarnings(do.call(RNGkind, as.list(old_kind)))
    if (is.null(old_seed)) {
      if (exists(".Random.seed", envir = globalenv(), inherits = FALSE))
        rm(".Random.seed", envir = globalenv())
    } else {
      assign(".Random.seed", old_seed, envir = globalenv())
    }
  }, add = TRUE)
  set.seed(seed, kind = "Mersenne-Twister", normal.kind = "Inversion",
           sample.kind = "Rejection")
  index_start <- 1000L

  # 1. Base Continuous Features (Linear, Non-linear, etc.)
  f1 <- runif(n_samples, 0, 100)
  f2 <- f1 + rnorm(n_samples, 0, 5)
  f3 <- runif(n_samples, 0, 100)
  # 0-based rank of f3, as numpy's argsort(argsort(f3)).
  f4_raw <- sin((rank(f3, ties.method = "first") - 1) * (2 * pi / n_samples)) * 50 + 50
  f5 <- runif(n_samples, 0, 100)
  f6_raw <- 50 + c(-1, 1)[sample.int(2L, n_samples, replace = TRUE)] * (f5 / 2) +
    rnorm(n_samples, 0, 5)

  raw_df <- data.frame(Feature_1 = f1, Feature_2 = f2, Feature_3 = f3,
                       Feature_4 = f4_raw, Feature_5 = f5, Feature_6 = f6_raw,
                       row.names = index_start + seq_len(n_samples) - 1L)
  scaled_df <- raw_df
  scaled_df[] <- lapply(raw_df, function(x) .min_max_scale(pmin(pmax(x, 0), 100)))

  # 2. Process Configuration: Categorical Features & Ground Truths
  cat_config <- config_dict[["feature_generators"]][["categorical_features"]] %||% list()
  ground_truths <- config_dict[["ground_truths"]] %||% list()

  # labels_only: emit the reserved 'Cohort_Class' column and nothing else.
  enabled <- flag(cat_config[["enable"]])
  labels_only <- enabled && flag(cat_config[["labels_only"]])
  if (labels_only) {
    warning(
      "'labels_only': emitting ONLY the reserved 'Cohort_Class' column, drawn ",
      "uniformly, and none of the six engineered features. The result carries ",
      "labels and no geometry. Use it for label-only workflows; it is not a ",
      "general-purpose fabrication mode.", call. = FALSE)
  }

  final_df <- if (labels_only) data.frame(row.names = row.names(scaled_df)) else scaled_df

  if (enabled) {
    labels <- unlist(cat_config[["labels"]] %||% c("Class_0", "Class_1"))
    clustering_config <- ground_truths[["class_clustering"]] %||% list()
    if (labels_only) {
      col_name <- "Cohort_Class"
      values <- labels[sample.int(length(labels), n_samples, replace = TRUE)]
    } else if (flag(clustering_config[["enforce_perfect_separation"]])) {
      message("Applying perfect separation ground truth to categorical labels...")
      # Perfect separation: class is the Feature_1 percentile bin, so a
      # clustering algorithm recovers a 1:1 label/cluster match.
      col_name <- clustering_config[["target_label"]] %||% "Cohort_Class"
      if (n_samples == 1L) {
        values <- factor(labels[[1L]], levels = labels)
      } else {
        x <- scaled_df[["Feature_1"]]
        edges <- quantile(x, probs = seq(0, 1, length.out = length(labels) + 1L), names = FALSE)
        values <- cut(x, breaks = edges, labels = labels, include.lowest = TRUE, right = TRUE)
      }
    } else {
      # A stream of its own from the seed, not the features' stream.
      set.seed(seed)
      col_name <- "Cohort_Class"
      values <- labels[sample.int(length(labels), n_samples, replace = TRUE)]
    }
    final_df[[col_name]] <- values
  }

  # 3. Save Output
  if (!is.null(output_file) && nzchar(output_file)) {
    tryCatch({
      utils::write.csv(final_df, output_file, row.names = FALSE)
      message("Saved synthetic data to: ", output_file)
    }, error = function(e) {
      warning("Failed to save file: ", conditionMessage(e), call. = FALSE)
    })
  }

  final_df
}
