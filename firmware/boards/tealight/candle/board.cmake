board_runner_args(probe-rs "--chip=EFR32BG22C112F352")
include(${ZEPHYR_BASE}/boards/common/probe-rs.board.cmake)
board_runner_args(jlink "--device=EFR32BG22C112F352GM32" "--reset-after-load")
include(${ZEPHYR_BASE}/boards/common/jlink.board.cmake)
