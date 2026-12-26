CC ?= cc
UNAME_S := $(shell uname -s)

ifeq ($(UNAME_S),Darwin)
  LIB := libgk_demo.dylib
  FLAGS := -dynamiclib -fPIC
else
  LIB := libgk_demo.so
  FLAGS := -shared -fPIC
endif

all: $(LIB)

$(LIB): gk_demo.c
	$(CC) $(FLAGS) -O2 -Wall -Wextra -o $@ $<

clean:
	rm -f libgk_demo.so libgk_demo.dylib
