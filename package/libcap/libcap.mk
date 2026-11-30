################################################################################
#
# additional libcap logic
#
################################################################################

# create capability.conf
script_dir=$(BR2_EXTERNAL_NABLA_PATH)/scripts
define LIBCAP_CREATE_CONFIG
	$(INSTALL) -m 0755 -d "$(TARGET_DIR)/etc/security"
	"$(HOST_DIR)/bin/python" "$(script_dir)/libcap_conf.py" \
		"$(BR2_CONFIG)" \
		"$(TARGET_DIR)/etc/security/capability.conf"
endef
LIBCAP_POST_INSTALL_TARGET_HOOKS += LIBCAP_CREATE_CONFIG

define LIBCAP_INSTALL_INIT_SYSV
	$(INSTALL) -m 0755 -D $(BR2_EXTERNAL)/package/libcap/S29setcaps \
		$(TARGET_DIR)/etc/init.d/S29setcaps
endef
