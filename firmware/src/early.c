/* A 40 ms flash right after reset, before the crystal and everything else starts.
 * On a new board this tells "the chip runs" apart from "the crystal doesn't". */
#include <em_device.h>

void soc_reset_hook(void)
{
	/* Straight from reset: 20 MHz internal clock, secure register addresses. */
	CMU_S->CLKEN0_SET = CMU_CLKEN0_GPIO;
	(void)CMU_S->CLKEN0;
	GPIO_S->P_SET[0].DOUT = 1UL << 5;
	GPIO_S->P_SET[0].MODEL = GPIO_P_MODEL_MODE5_PUSHPULL;
	for (int i = 0; i < 200000; i++) {
		__asm__ volatile("nop");
	}
	GPIO_S->P_CLR[0].DOUT = 1UL << 5;
}
