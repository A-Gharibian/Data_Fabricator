library(testthat)
local_edition(3)

# testthat runs a test file from its own folder, so this path is relative to R/tests.
source("../fabricated_generator.R", local = TRUE)

gen <- function(...) suppressMessages(generate_synthetic_data(output_file = NULL, ...))


test_that("default data is deterministic and scaled", {
  first <- gen(n_samples = 32, seed = 7)
  second <- gen(n_samples = 32, seed = 7)

  expect_identical(names(first), paste0("Feature_", 1:6))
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
  gen(n_samples = 200, seed = 42)

  expect_identical(RNGkind(), kind)
  expect_identical(get(".Random.seed", envir = globalenv()), state)
})


test_that("labels_only returns the reserved label column", {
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
  expect_identical(nrow(data), 24L)
  expect_true(all(data[["Cohort_Class"]] %in% c("Control", "Treatment")))
  expect_s3_class(data, "data.frame")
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
  expect_identical(data[["Group"]], factor("Control", levels = labels))
})
