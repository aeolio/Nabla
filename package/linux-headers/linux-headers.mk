################################################################################
#
# linux-headers fragment file
#
################################################################################

# Exclude some source files from extraction
# RT patch for Linux versions from 4.19 contains also changes in sample code
LINUX_HEADERS_EXCLUDES = configs *.bmp
ifeq ($(BR2_PACKAGE_HOST_LINUX_HEADERS_CUSTOM_3_18),y)
LINUX_HEADERS_EXCLUDES += samples
endif
ifeq ($(BR2_PACKAGE_HOST_LINUX_HEADERS_CUSTOM_4_4),y)
LINUX_HEADERS_EXCLUDES += samples
endif

# remove stale build versions of linux and linux-headers
define LINUX_HEADERS_REMOVE_STALE
	find $(BUILD_DIR) \
		-maxdepth 1 \
		-type d \
		-regex .*/linux-[headers-]*[0-9]*\.[0-9]*[.-]*[rc0-9]* \
		-prune \
		-exec sh -c \
			'f=$$(basename $$0); \
			if [ "$${f##linux*-}" != "$(LINUX_VERSION)" ]; then \
				rm -fr "$$0"; \
			fi' \
			"{}" \;
endef
LINUX_HEADERS_PRE_DOWNLOAD_HOOKS += LINUX_HEADERS_REMOVE_STALE

# propagate the processor number from Config.in to the linux kernel
ifneq ($(NABLA_NR_CPUS),1)
define LINUX_HEADERS_LINUX_CONFIG_FIXUPS
	$(call KCONFIG_SET_OPT,CONFIG_NR_CPUS,$(NABLA_NR_CPUS))
endef
# this is necessary because fragment files do not get processed by inner-generic-package
PACKAGES_LINUX_CONFIG_FIXUPS += $(LINUX_HEADERS_LINUX_CONFIG_FIXUPS)$(sep)
endif
