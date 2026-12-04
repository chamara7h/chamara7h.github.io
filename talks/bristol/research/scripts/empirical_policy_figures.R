# Render the paper's two empirical inventory figures on a taller slide canvas.
# Usage: Rscript scripts/empirical_policy_figures.R /path/to/phd_project_wp2
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1L) stop("Supply the root of the WP2 repository.")
wp2 <- normalizePath(args[[1]])
project_path <- function(path) file.path(wp2, path)
paper_code <- project_path("writings/pom/r_scripts/paper")
script <- sub("^--file=", "", grep("^--file=", commandArgs(), value = TRUE)[1])
assets <- file.path(dirname(dirname(normalizePath(script))), "assets")

# The unmet-demand figure uses the data and theme defined by the service figure.
# Evaluate the same R chunks as the paper so the coordinates, free axes and
# non-dominated frontier come from the underlying, unrounded simulation results.
paper_plot <- function(filename) {
  lines <- readLines(file.path(paper_code, filename), encoding = "UTF-8")
  code <- lines[!grepl("^\x60\x60\x60", lines)]
  eval(parse(text = code), envir = .GlobalEnv)
}

service <- paper_plot("10-section_5_fig_empirical_inventory_value.qmd")
unmet <- paper_plot("11-section_5_fig_empirical_lost_demand.qmd")
colours <- setNames(rep("#959ba2", length(model_levels)), model_levels)
colours[c("TCKF", "System-Generated", "Demand Planner")] <- c("#0072b2", "#ca5000", "#a14183")
symbols <- model_shape_values
symbols[c("TCKF", "System-Generated", "Demand Planner")] <- c(16, 17, 18)

# Verify the numerical results against every row of the submitted empirical table.
reported <- readr::read_csv(file.path(dirname(assets), "data", "inventory_results.csv"),
                           show_col_types = FALSE)
check <- dplyr::inner_join(plot_df_emp_inv, reported, by = c("policy", "model"))
stopifnot(nrow(check) == 128L, nrow(reported) == 128L,
          all(abs(check$csl.x - check$csl.y) <= 0.00051),
          all(abs(check$lost_demand_rate - check$lost_demand) <= 0.00051),
          all(abs(check$total_proxy_inventory_value - check$proxy_value) <= 0.51))

for (name in c("service", "unmet")) {
  figure <- if (name == "service") service else unmet
  figure <- figure +
    scale_colour_manual(values = colours) +
    scale_shape_manual(values = symbols)
  ggsave(file.path(assets, paste0("policies-", name, "-tall.png")), figure,
         device = ragg::agg_png, width = 16, height = 7.75, units = "in",
         dpi = 216, bg = "white")
}

