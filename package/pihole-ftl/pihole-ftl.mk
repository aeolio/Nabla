################################################################################
#
# pihole-ftl
#
################################################################################

PIHOLE_FTL_VERSION = 6.9.1
PIHOLE_FTL_SITE = $(call github,pi-hole,FTL,v$(PIHOLE_FTL_VERSION))
PIHOLE_FTL_LICENSE = EUPL-1.2
PIHOLE_FTL_LICENSE_FILES = LICENSE

PIHOLE_FTL_DEPENDENCIES += \
	libidn2 \
	libunistring \
	nettle

# CMake embeds these variables into the version.c file
PIHOLE_FTL_BUILD_ENV = \
	GIT_BRANCH="master" \
	CI_ARCH=$(BR2_ARCH) \
	GIT_VERSION="$(PIHOLE_FTL_VERSION)" \
	GIT_TAG="v$(PIHOLE_FTL_VERSION)" \
	GIT_HASH="n/a" \
	GIT_DATE="$(shell date -r $(@D)/README.md -Idate)"

# Pi-hole FTL uses its own set of compiler options, so set the build type
# to switch between debug and release builds
ifeq ($(BR2_ENABLE_DEBUG), y)
	PIHOLE_FTL_CONF_OPTS += -DCMAKE_BUILD_TYPE=Debug
else
	PIHOLE_FTL_CONF_OPTS += -DCMAKE_BUILD_TYPE=Release
endif

# build with gravity support
ifeq ($(BR2_PACKAGE_PIHOLE_FTL_GRAVITY),y)
PIHOLE_FTL_DEPENDENCIES += libcurl openssl
PIHOLE_FTL_CONF_OPTS += -DGRAVITY=ON
else
PIHOLE_FTL_CONF_OPTS += -DGRAVITY=OFF
endif

ifeq ($(BR2_PACKAGE_PIHOLE_FTL_READLINE),y)
PIHOLE_FTL_DEPENDENCIES += readline
PIHOLE_FTL_CONF_OPTS += -DUSE_READLINE=ON
else
PIHOLE_FTL_CONF_OPTS += -DUSE_READLINE=OFF
endif

ifeq ($(BR2_PACKAGE_PIHOLE_FTL_TLS),y)
PIHOLE_FTL_DEPENDENCIES += mbedtls
PIHOLE_FTL_CONF_OPTS += -DUSE_MBED_TLS=ON
else
PIHOLE_FTL_CONF_OPTS += -DUSE_MBED_TLS=OFF
endif

# build locations
PIHOLE_FTL_CMAKEFILE = $(@D)/src/CMakeLists.txt
# target locations
PIHOLE_FTL_CONFIGDIR = etc/pihole

# development workaround: add gravity feature
define PIHOLE_FTL_GRAVITY
	ln -fs $(PIHOLE_FTL_PKGDIR)/extrafiles/col_table.h $(@D)/src/col_table.h
	ln -fs $(PIHOLE_FTL_PKGDIR)/extrafiles/gravity.c $(@D)/src/gravity.c
	ln -fs $(PIHOLE_FTL_PKGDIR)/extrafiles/gravity.h $(@D)/src/gravity.h
endef
PIHOLE_FTL_PRE_CONFIGURE_HOOKS += PIHOLE_FTL_GRAVITY

# pi-hole unconditionally defines stack-protector-strong, which
# leads to linker errors in toolchains without this feature
ifeq ($(BR2_TOOLCHAIN_HAS_SSP),)
define PIHOLE_FTL_DISABLE_STACK_PROTECTOR
	$(SED) '/HARDENING_FLAGS/ s/-fstack-protector[-a-z]*//' $(PIHOLE_FTL_CMAKEFILE)
endef
PIHOLE_FTL_PRE_CONFIGURE_HOOKS += PIHOLE_FTL_DISABLE_STACK_PROTECTOR
endif

# pihole-ftl tries to link against libermcap
define PIHOLE_FTL_LIBTERMCAP
	ln -fs ncurses.pc $(STAGING_DIR)/usr/lib/pkgconfig/termcap.pc
endef
PIHOLE_FTL_PRE_BUILD_HOOKS += PIHOLE_FTL_LIBTERMCAP

# install configuration file, create log directory
define PIHOLE_FTL_INSTALL_EXTRA_FILES
	$(INSTALL) -m 755 -d $(TARGET_DIR)/$(PIHOLE_FTL_CONFIGDIR)
	$(INSTALL) -m 0644 -D $(PIHOLE_FTL_PKGDIR)/pihole.toml \
		$(TARGET_DIR)/$(PIHOLE_FTL_CONFIGDIR)/pihole.toml
	$(INSTALL) -m 755 -d $(TARGET_DIR)/var/log/pihole
endef
PIHOLE_FTL_POST_INSTALL_TARGET_HOOKS += PIHOLE_FTL_INSTALL_EXTRA_FILES

# for the patched version, create a gravity applet
ifeq ($(BR2_PACKAGE_PIHOLE_FTL_GRAVITY),y)
define PIHOLE_FTL_GRAVITY_APPLET
	ln -fs /usr/bin/pihole-FTL $(TARGET_DIR)/usr/bin/gravity
endef
PIHOLE_FTL_POST_INSTALL_TARGET_HOOKS += PIHOLE_FTL_GRAVITY_APPLET
endif

define PIHOLE_FTL_INSTALL_INIT_SYSV
	$(INSTALL) -m 0755 -D $(PIHOLE_FTL_PKGDIR)/S50pihole-FTL \
		$(TARGET_DIR)/etc/init.d/S50pihole-FTL
endef

# ftldns user
define PIHOLE_FTL_USERS
	pihole -1 pihole -1 * - - - ftldns daemon
endef

$(eval $(cmake-package))
