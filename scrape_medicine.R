#!/usr/bin/env Rscript
# 한국 식품의약품안전처(MFDS) 의약품 식별정보 다운로드 스크립트 (R 버전)
#
# 사용법:
#   Rscript scrape_medicine.R --api-key YOUR_API_KEY
#
# 필요한 패키지 설치:
#   install.packages(c("httr", "xml2", "jsonlite", "dplyr", "stringr", "optparse"))

# 패키지 로드
suppressPackageStartupMessages({
  library(httr)
  library(xml2)
  library(jsonlite)
  library(dplyr)
  library(stringr)
  library(optparse)
})

# 커맨드라인 옵션 파싱
option_list <- list(
  make_option(c("--api-key"), type="character", default=NULL,
              help="공공데이터포털 API 인증키", metavar="character"),
  make_option(c("--output-dir"), type="character", default="medicine_data",
              help="출력 디렉토리 [기본값: %default]", metavar="character"),
  make_option(c("--num-rows"), type="integer", default=100,
              help="페이지당 가져올 항목 수 [기본값: %default]", metavar="integer")
)

opt_parser <- OptionParser(option_list=option_list)
opt <- parse_args(opt_parser)

# MedicineScraper 클래스 (R6 사용하지 않고 함수형으로 구현)

# API 기본 URL
API_BASE_URL <- "http://apis.data.go.kr/1471000/MdcinGrnIdntfcInfoService01"

# 출력 디렉토리 생성
create_output_dirs <- function(output_dir) {
  if (!dir.exists(output_dir)) {
    dir.create(output_dir, recursive = TRUE)
  }

  images_dir <- file.path(output_dir, "images")
  if (!dir.exists(images_dir)) {
    dir.create(images_dir, recursive = TRUE)
  }

  return(list(
    output_dir = output_dir,
    images_dir = images_dir
  ))
}

# 파일명 안전하게 변환
sanitize_filename <- function(filename) {
  # 파일명에 사용할 수 없는 문자 제거
  filename <- str_replace_all(filename, "[<>:\"/\\\\|?*]", "_")
  # 길이 제한
  filename <- str_sub(filename, 1, 100)
  return(filename)
}

# 이미지 다운로드
download_image <- function(url, filepath) {
  tryCatch({
    response <- GET(url, timeout(10))
    if (status_code(response) == 200) {
      writeBin(content(response, "raw"), filepath)
      cat(sprintf("Downloaded: %s\n", basename(filepath)))
      return(TRUE)
    } else {
      cat(sprintf("Failed to download (status %d): %s\n",
                  status_code(response), basename(filepath)))
      return(FALSE)
    }
  }, error = function(e) {
    cat(sprintf("Error downloading %s: %s\n", basename(filepath), e$message))
    return(FALSE)
  })
}

# API를 통해 의약품 목록 조회
fetch_medicine_list_api <- function(api_key, page_no = 1, num_of_rows = 100) {
  endpoint <- paste0(API_BASE_URL, "/getMdcinGrnIdntfcInfoList01")

  params <- list(
    serviceKey = api_key,
    pageNo = page_no,
    numOfRows = num_of_rows,
    type = "xml"
  )

  tryCatch({
    cat(sprintf("Fetching page %d...\n", page_no))

    response <- GET(endpoint, query = params, timeout(30))

    if (status_code(response) != 200) {
      cat(sprintf("API request failed with status: %d\n", status_code(response)))
      return(NULL)
    }

    # XML 파싱
    xml_content <- content(response, "text", encoding = "UTF-8")
    xml_doc <- read_xml(xml_content)

    # 전체 개수 확인
    total_count_node <- xml_find_first(xml_doc, ".//totalCount")
    total_count <- if (!is.na(total_count_node)) {
      as.integer(xml_text(total_count_node))
    } else {
      0
    }

    # 아이템 파싱
    items <- xml_find_all(xml_doc, ".//item")

    if (length(items) == 0) {
      return(list(
        items = data.frame(),
        total_count = total_count,
        page_no = page_no,
        num_of_rows = num_of_rows
      ))
    }

    # 데이터프레임으로 변환
    medicines_list <- lapply(items, function(item) {
      children <- xml_children(item)
      medicine <- setNames(
        lapply(children, xml_text),
        xml_name(children)
      )
      return(as.data.frame(medicine, stringsAsFactors = FALSE))
    })

    medicines_df <- bind_rows(medicines_list)

    return(list(
      items = medicines_df,
      total_count = total_count,
      page_no = page_no,
      num_of_rows = num_of_rows
    ))

  }, error = function(e) {
    cat(sprintf("API request error: %s\n", e$message))
    return(NULL)
  })
}

# API를 사용하여 전체 의약품 정보 수집
scrape_with_api <- function(api_key, output_dir, num_of_rows = 100) {
  cat("Starting API-based data collection...\n\n")

  # 출력 디렉토리 생성
  dirs <- create_output_dirs(output_dir)

  all_medicines <- data.frame()
  page_no <- 1

  repeat {
    result <- fetch_medicine_list_api(api_key, page_no, num_of_rows)

    if (is.null(result) || nrow(result$items) == 0) {
      break
    }

    items <- result$items
    all_medicines <- bind_rows(all_medicines, items)

    cat(sprintf("Retrieved %d items (Total: %d/%d)\n",
                nrow(items), nrow(all_medicines), result$total_count))

    # 이미지 다운로드
    for (i in 1:nrow(items)) {
      medicine <- items[i, ]

      item_name <- if ("ITEM_NAME" %in% names(medicine)) {
        medicine$ITEM_NAME
      } else {
        sprintf("unknown_%d_%d", page_no, i)
      }

      item_seq <- if ("ITEM_SEQ" %in% names(medicine)) {
        medicine$ITEM_SEQ
      } else {
        sprintf("%d_%d", page_no, i)
      }

      # 이미지 URL
      img_url <- if ("ITEM_IMAGE" %in% names(medicine) &&
                     !is.na(medicine$ITEM_IMAGE) &&
                     medicine$ITEM_IMAGE != "") {
        medicine$ITEM_IMAGE
      } else {
        NULL
      }

      if (!is.null(img_url)) {
        # 안전한 파일명 생성
        safe_name <- sanitize_filename(item_name)
        filename <- sprintf("%s_%s.jpg", item_seq, safe_name)
        filepath <- file.path(dirs$images_dir, filename)

        download_image(img_url, filepath)

        Sys.sleep(0.1)  # API 부하 방지
      }
    }

    # 마지막 페이지 확인
    if (nrow(all_medicines) >= result$total_count) {
      break
    }

    page_no <- page_no + 1
    Sys.sleep(0.5)  # 페이지 간 대기
  }

  # JSON으로 저장
  output_file <- file.path(output_dir, "medicines.json")
  write_json(all_medicines, output_file, pretty = TRUE, auto_unbox = TRUE)

  # CSV로도 저장
  csv_file <- file.path(output_dir, "medicines.csv")
  write.csv(all_medicines, csv_file, row.names = FALSE, fileEncoding = "UTF-8")

  cat(sprintf("\n✓ Total %d medicines collected\n", nrow(all_medicines)))
  cat(sprintf("✓ Data saved to: %s\n", output_file))
  cat(sprintf("✓ CSV saved to: %s\n", csv_file))
  cat(sprintf("✓ Images saved to: %s\n", dirs$images_dir))

  return(all_medicines)
}

# 메인 함수
main <- function() {
  if (is.null(opt$`api-key`)) {
    cat("Error: API key is required\n\n")
    cat("사용법:\n")
    cat("  Rscript scrape_medicine.R --api-key YOUR_API_KEY\n\n")
    cat("API 키 발급:\n")
    cat("  1. https://www.data.go.kr/ 방문\n")
    cat("  2. '의약품 식별정보' 검색\n")
    cat("  3. 회원가입 및 활용신청\n")
    cat("  4. API 인증키 발급\n\n")
    quit(status = 1)
  }

  # 스크레이핑 실행
  medicines <- scrape_with_api(
    api_key = opt$`api-key`,
    output_dir = opt$`output-dir`,
    num_of_rows = opt$`num-rows`
  )

  cat("\nDone!\n")
}

# 스크립트 실행
if (!interactive()) {
  main()
}
