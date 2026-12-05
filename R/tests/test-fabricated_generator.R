library(testthat)
local_edition(3)

# testthat runs a test file from its own folder, so this path is relative to R/tests.
source("../fabricated_generator.R", local = TRUE)

gen <- function(...) suppressMessages(generate_synthetic_data(output_file = NULL, ...))


test_that("default data is deterministic and scaled", {
  first <- gen(n_samples = 32, seed = 7)
  second <- gen(n_samples = 32, seed = 7)

  expect_identical(names(first), paste0("Feature_", 1:6))
  expect_identical(row.names(first), as.character(1000:1031))
  expect_identical(dim(first), c(32L, 6L))
  expect_identical(first, second)
  expect_true(all(first >= 0 & first <= 1))
})


test_that("interleaved seeds reproduce exactly", {
  # A, B, A: state carried from one call to the next would change the third.
  first <- gen(n_samples = 200, seed = 42)
  gen(n_samples = 200, seed = 7)
  third <- gen(n_samples = 200, seed = 42)

  expect_identical(first, third)
})


test_that("different seeds give different data", {
  # A generator that ignored its seed would pass the reproducibility tests.
  first <- gen(n_samples = 200, seed = 42)
  second <- gen(n_samples = 200, seed = 7)

  expect_false(identical(first[["Feature_1"]], second[["Feature_1"]]))
})


test_that("the global RNG does not change the output", {
  before <- gen(n_samples = 200, seed = 42)
  withr::local_seed(999, .rng_kind = "L'Ecuyer-CMRG")
  runif(10000)
  after <- gen(n_samples = 200, seed = 42)

  expect_identical(before, after)
})


test_that("the caller's RNG kind and state are left untouched", {
  withr::local_seed(999, .rng_kind = "L'Ecuyer-CMRG")
  kind <- RNGkind()
  state <- get(".Random.seed", envir = globalenv())
  config <- list(
    feature_generators = list(
      categorical_features = list(enable = TRUE, labels = c("A", "B"))
    )
  )

  gen(n_samples = 200, seed = 42, config_dict = config)

  expect_identical(RNGkind(), kind)
  expect_identical(get(".Random.seed", envir = globalenv()), state)
})


test_that("labels_only warns and returns the reserved label column", {
  config <- list(
    feature_generators = list(
      categorical_features = list(
        enable = TRUE,
        labels_only = TRUE,
        labels = c("Control", "Treatment")
      )
    )
  )

  expect_warning(
    data <- gen(n_samples = 24, seed = 3, config_dict = config),
    "labels_only"
  )

  expect_identical(names(data), "Cohort_Class")
  expect_identical(row.names(data), as.character(1000:1023))
  expect_identical(nrow(data), 24L)
  expect_true(all(data[["Cohort_Class"]] %in% c("Control", "Treatment")))
  expect_s3_class(data, "data.frame")
})


test_that("perfect separation bins Feature_1 into ordered quantiles", {
  labels <- paste0("Class_", 0:3)
  config <- list(
    feature_generators = list(
      categorical_features = list(enable = TRUE, labels = labels)
    ),
    ground_truths = list(
      class_clustering = list(
        enforce_perfect_separation = TRUE,
        target_label = "Cohort_Class"
      )
    )
  )

  data <- gen(n_samples = 200, seed = 42, config_dict = config)

  expect_identical(names(data), c(paste0("Feature_", 1:6), "Cohort_Class"))
  expect_s3_class(data[["Cohort_Class"]], "factor")
  expect_identical(levels(data[["Cohort_Class"]]), labels)
  expect_identical(as.integer(table(data[["Cohort_Class"]])), rep(50L, 4L))
  for (i in 1:3) {
    left <- data[["Feature_1"]][data[["Cohort_Class"]] == labels[[i]]]
    right <- data[["Feature_1"]][data[["Cohort_Class"]] == labels[[i + 1L]]]
    expect_lte(max(left), min(right))
  }
})


test_that("perfect separation assigns the first label to a single row", {
  labels <- c("Control", "Treatment")
  config <- list(
    feature_generators = list(
      categorical_features = list(enable = TRUE, labels = labels)
    ),
    ground_truths = list(
      class_clustering = list(enforce_perfect_separation = TRUE, target_label = "Group")
    )
  )

  data <- gen(n_samples = 1, config_dict = config)

  expect_identical(dim(data), c(1L, 7L))
  expect_true(all(data[, 1:6] == 0))
  expect_identical(data[["Group"]], factor("Control", levels = labels))
})


test_that("random categorical labels use an independent stream from features", {
  plain <- gen(n_samples = 80, seed = 11)
  labels <- paste0("Class_", 0:3)
  config <- list(
    feature_generators = list(
      categorical_features = list(enable = TRUE, labels = labels)
    )
  )

  labelled <- gen(n_samples = 80, seed = 11, config_dict = config)

  expect_identical(labelled[, 1:6], plain)
  expect_true(all(labelled[["Cohort_Class"]] %in% labels))
})


test_that("output_file writes CSV matching the returned frame", {
  out <- withr::local_tempfile(fileext = ".csv")

  returned <- suppressMessages(
    generate_synthetic_data(n_samples = 16, output_file = out, seed = 9)
  )

  expect_true(file.exists(out))
  written <- utils::read.csv(out)
  expected <- returned
  row.names(expected) <- NULL
  expect_equal(written, expected)
})


test_that("invalid n_samples and seed arguments are refused", {
  for (bad_n in list(0, -1, 1.5, NA_real_, "10", c(4, 5))) {
    expect_error(gen(n_samples = bad_n), "n_samples")
  }
  for (bad_seed in list(-1, 1.5, NA_real_, "42", c(1, 2), .Machine$integer.max + 1)) {
    expect_error(gen(seed = bad_seed), "seed")
  }
})
