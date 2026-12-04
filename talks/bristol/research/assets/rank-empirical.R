# Rebuild slide 11's expanded empirical comparison from the WP2 point-error file.
# Rscript rank-empirical.R path/to/emp_ex_point_acc_origin.rds path/to/rank-empirical.svg
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2L)
errors <- as.data.frame(readRDS(args[1]))
keys <- c("site_code", "product_code", "date")
stopifnot(!anyDuplicated(errors[c(keys, "model")]))

# Calendar dates align the operational and fitted-model forecasts. Their origin IDs differ.
wide <- reshape(errors[c(keys, "model", "rmse")], idvar = keys,
                timevar = "model", direction = "wide")
matched <- wide[complete.cases(wide), ]
err <- as.matrix(matched[startsWith(names(matched), "rmse.")])
colnames(err) <- sub("^rmse[.]", "", colnames(err))
relative <- err / err[, "tckf"]
relative[err[, "tckf"] == 0, ] <- 1  # Paper's convention for a zero benchmark error.
series <- interaction(matched$site_code, matched$product_code, drop = TRUE)
average <- rowsum(relative, series) / as.numeric(table(series))
ranks <- t(apply(average, 1, rank, ties.method = "average"))
score <- sort(colMeans(ranks))
k <- length(score)
n <- nrow(ranks)
half_cd <- qtukey(.95, k, Inf) / sqrt(2) * sqrt(k * (k + 1) / (6 * n)) / 2
stopifnot(k == 16, all(is.finite(relative)), all(rowSums(ranks) == k * (k + 1) / 2))

labels <- c(tckf="TCKF", system_gen="System-generated", demand_planner="Demand planner",
            ets="ETS", moving_average_reg="Censored Mean", sba="SBA", moving_average="Mean",
            timegpt="TimeGPT", arima_reg="Censored ARIMA", timegpt_reg="Censored TimeGPT",
            arima="ARIMA", lgbm_reg="Censored LightGBM", lgbm="LightGBM", naive="Naive",
            lr="Linear Regression", lr_reg="Censored Linear Regression")
colors <- c(tckf="#285e91", system_gen="#ad441d", demand_planner="#795083")
xpos <- function(x) 195 + 26 * x
line <- function(x1, y1, x2, y2, color, width)
  sprintf('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="%s"/>', x1,y1,x2,y2,color,width)
label <- function(x, y, value, size, color, anchor="start", weight=400)
  sprintf('<text x="%.2f" y="%.2f" fill="%s" text-anchor="%s" font-size="%s" font-weight="%s">%s</text>',x,y,color,anchor,size,weight,value)
svg <- c('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 548 408" role="img" font-family="Inter,Arial,sans-serif">',
         '<title>Empirical mean ranks for 16 point forecasts, with 95% Nemenyi comparison intervals</title>',
         sprintf('<desc>%d matched uncensored facility-product months from %d series. Ranked by mean relative error within each series.</desc>', nrow(matched), n),
         sprintf('<rect x="%.2f" y="10" width="%.2f" height="341" fill="#e3edf5"/>',xpos(min(score)-half_cd),52*half_cd))
for (tick in seq(2, 12, 2))
  svg <- c(svg,line(xpos(tick),10,xpos(tick),351,"#e2e5e8",1),label(xpos(tick),374,tick,17,"#212b49","middle"))
for (i in seq_along(score)) {
  id <- names(score)[i]
  focus <- id %in% names(colors)
  color <- if (focus) unname(colors[id]) else "#586777"
  x <- xpos(score[i])
  y <- 21 + (i - 1) * 21.4
  mark <- switch(id,
    system_gen=sprintf('<path d="M %.2f %.2f l 5 9 h -10 z" fill="%s"/>',x,y-5,color),
    demand_planner=sprintf('<path d="M %.2f %.2f l 5 5 -5 5 -5 -5 z" fill="%s"/>',x,y-5,color),
    sprintf('<circle cx="%.2f" cy="%.2f" r="%s" fill="%s"/>',x,y,if (focus) 5 else 3.5,color))
  svg <- c(svg,label(1,y+5,labels[id],16.5,color,weight=if (focus) 700 else 400),
           line(xpos(score[i]-half_cd),y,xpos(score[i]+half_cd),y,color,2), mark)
  if (focus) svg <- c(svg,label(xpos(score[i]+half_cd)+5,y+4,sprintf("%.2f",score[i]),15,color,weight=700))
}
svg <- c(svg,label(377,403,"Mean rank",18,"#212b49","middle"),"</svg>")
writeLines(enc2utf8(svg),args[2],useBytes=TRUE)
print(round(score,2))

