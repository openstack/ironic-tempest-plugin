# Copyright 2012 OpenStack Foundation
# Copyright 2013 IBM Corp.
# All Rights Reserved.
#
#    Licensed under the Apache License, Version 2.0 (the "License"); you may
#    not use this file except in compliance with the License. You may obtain
#    a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#    WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing permissions and limitations
#    under the License.

import time

from oslo_log import log as logging
from tempest.common import waiters
from tempest import config
from tempest.lib.common import api_version_utils
from tempest.lib.common.utils.linux import remote_client
from tempest.lib.common.utils import test_utils
from tempest.lib import exceptions as lib_exc

from ironic_tempest_plugin.common import utils
from ironic_tempest_plugin.common import waiters as ironic_waiters
from ironic_tempest_plugin import manager

CONF = config.CONF
LOG = logging.getLogger(__name__)


def retry_on_conflict(func):
    def inner(*args, **kwargs):
        # TODO(vsaienko): make number of retries and delay between
        # them configurable in future.
        for att in range(10):
            try:
                return func(*args, **kwargs)
            except lib_exc.Conflict:
                if att == 9:
                    raise
                time.sleep(3)
    return inner


# power/provision states as of icehouse
class BaremetalPowerStates(object):
    """Possible power states of an Ironic node."""
    POWER_ON = 'power on'
    POWER_OFF = 'power off'
    REBOOT = 'rebooting'
    SUSPEND = 'suspended'


class BaremetalProvisionStates(object):
    """Possible provision states of an Ironic node."""
    ENROLL = 'enroll'
    NOSTATE = None
    AVAILABLE = 'available'
    INIT = 'initializing'
    ACTIVE = 'active'
    BUILDING = 'building'
    DEPLOYWAIT = 'wait call-back'
    DEPLOYING = 'deploying'
    DEPLOYFAIL = 'deploy failed'
    DEPLOYDONE = 'deploy complete'
    DELETING = 'deleting'
    DELETED = 'deleted'
    ERROR = 'error'
    MANAGEABLE = 'manageable'
    RESCUE = 'rescue'


class BaremetalScenarioTest(manager.ScenarioTest):

    credentials = ['primary', 'admin', 'system_admin']
    min_microversion = None
    max_microversion = api_version_utils.LATEST_MICROVERSION

    @classmethod
    def skip_checks(cls):
        super(BaremetalScenarioTest, cls).skip_checks()
        if not CONF.service_available.ironic:
            raise cls.skipException('Ironic is not enabled.')
        # This is the configuration based skip test
        cfg_min_version = CONF.baremetal.min_microversion
        cfg_max_version = CONF.baremetal.max_microversion
        api_version_utils.check_skip_with_microversion(cls.min_microversion,
                                                       cls.max_microversion,
                                                       cfg_min_version,
                                                       cfg_max_version)

    @classmethod
    def setup_clients(cls):
        super(BaremetalScenarioTest, cls).setup_clients()
        if CONF.enforce_scope.ironic:
            client = cls.os_system_admin.baremetal.BaremetalClient()
        else:
            client = cls.os_admin.baremetal.BaremetalClient()

        # This is the automatic based upon remote version skip check,
        # as it requires an API client to obtain the remote version.
        if cls.min_microversion or cls.max_microversion:
            api_min, api_max = client.get_min_max_api_microversions()
            api_version_utils.check_skip_with_microversion(
                cls.min_microversion,
                cls.max_microversion,
                api_min,
                api_max)

        cls.baremetal_client = client

    @classmethod
    def resource_setup(cls):
        super(BaremetalScenarioTest, cls).resource_setup()
        # allow any issues obtaining the node list to raise early
        cls.baremetal_client.list_nodes()

    @classmethod
    def wait_provisioning_state(cls, node_id, state, timeout=60, interval=10,
                                abort_on_error_state=True):
        ironic_waiters.wait_for_bm_node_status(
            cls.baremetal_client, node_id=node_id, attr='provision_state',
            status=state, timeout=timeout, interval=interval,
            abort_on_error_state=abort_on_error_state)

    @classmethod
    def wait_power_state(cls, node_id, state):
        ironic_waiters.wait_for_bm_node_status(
            cls.baremetal_client, node_id=node_id, attr='power_state',
            status=state, timeout=CONF.baremetal.power_timeout)

    def wait_node(self, instance_id):
        """Waits for a node to be associated with instance_id."""
        ironic_waiters.wait_node_instance_association(self.baremetal_client,
                                                      instance_id)

    @classmethod
    def wait_for_agent_heartbeat(cls, node_id, timeout=None,
                                 abort_on_error_state=True):
        ironic_waiters.wait_node_value_in_field(
            cls.baremetal_client,
            node_id=node_id,
            field='driver_internal_info',
            value='agent_last_heartbeat',
            timeout=timeout or CONF.baremetal.deploywait_timeout,
            interval=20,
            abort_on_error_state=abort_on_error_state)

    @classmethod
    def get_node(cls, node_id=None, instance_id=None, api_version=None):
        return utils.get_node(cls.baremetal_client, node_id, instance_id,
                              api_version)

    def get_ports(self, node_uuid):
        ports = []
        _, body = self.baremetal_client.list_node_ports(node_uuid)
        for port in body['ports']:
            _, p = self.baremetal_client.show_port(port['uuid'])
            ports.append(p)
        return ports

    def get_node_vifs(self, node_uuid, api_version='1.28'):
        _, body = self.baremetal_client.vif_list(node_uuid,
                                                 api_version=api_version)
        return body['vifs']

    def add_keypair(self):
        self.keypair = self.create_keypair()

    @classmethod
    @retry_on_conflict
    def update_node_driver(cls, node_id, driver, **interfaces):
        _, body = cls.baremetal_client.update_node(
            node_id, driver=driver, **interfaces)
        return body

    @classmethod
    @retry_on_conflict
    def update_node(cls, node_id, patch):
        cls.baremetal_client.update_node(node_id, patch=patch)

    @classmethod
    @retry_on_conflict
    def set_node_provision_state(cls, node_id, state, configdrive=None,
                                 clean_steps=None, rescue_password=None):
        cls.baremetal_client.set_node_provision_state(
            node_id, state, configdrive=configdrive,
            clean_steps=clean_steps, rescue_password=rescue_password)

    def verify_connectivity(self, ip=None):
        if ip:
            dest = self.get_remote_client(ip)
        else:
            dest = self.get_remote_client(self.instance)
        dest.validate_authentication()

    def boot_instance(self, clients=None, keypair=None,
                      net_id=None, fixed_ip=None, **create_kwargs):
        if clients is None:
            servers_client = self.os_primary.servers_client
        else:
            servers_client = clients.servers_client
        if keypair is None:
            keypair = self.keypair

        if any([net_id, fixed_ip]):
            network = {}
            if net_id:
                network['uuid'] = net_id
            if fixed_ip:
                network['fixed_ip'] = fixed_ip
            instance = self.create_server(
                key_name=keypair['name'],
                networks=[network],
                clients=clients,
                **create_kwargs
            )
        else:
            instance = self.create_server(
                key_name=keypair['name'],
                clients=clients,
                **create_kwargs
            )
        LOG.info("Server created: instance_id=%s", instance['id'])

        LOG.info("Waiting for node association for instance %s",
                 instance['id'])
        self.wait_node(instance['id'])
        node = self.get_node(instance_id=instance['id'])
        LOG.info("Node associated: node_uuid=%s", node['uuid'])

        LOG.info("Waiting for node %s to reach power state POWER_ON",
                 node['uuid'])
        self.wait_power_state(node['uuid'], BaremetalPowerStates.POWER_ON)
        LOG.info("Node %s is powered on", node['uuid'])

        LOG.info("Waiting for node %s to reach DEPLOYWAIT or ACTIVE "
                 "provision state", node['uuid'])
        self.wait_provisioning_state(
            node['uuid'],
            [BaremetalProvisionStates.DEPLOYWAIT,
             BaremetalProvisionStates.ACTIVE],
            timeout=CONF.baremetal.deploywait_timeout)
        LOG.info("Node %s reached expected provision state", node['uuid'])

        LOG.info("Waiting for node %s to reach ACTIVE provision state",
                 node['uuid'])
        self.wait_provisioning_state(node['uuid'],
                                     BaremetalProvisionStates.ACTIVE,
                                     timeout=CONF.baremetal.active_timeout,
                                     interval=45)
        LOG.info("Node %s is ACTIVE", node['uuid'])

        LOG.info("Waiting for server %s to reach ACTIVE status",
                 instance['id'])
        waiters.wait_for_server_status(servers_client,
                                       instance['id'], 'ACTIVE')
        LOG.info("Server %s is ACTIVE", instance['id'])

        node = self.get_node(instance_id=instance['id'])
        instance = servers_client.show_server(instance['id'])['server']

        return instance, node

    def reboot_node(self, instance, servers_client=None):
        if servers_client is None:
            servers_client = self.os_primary.servers_client
        servers_client.reboot_server(instance['id'], type='HARD')
        waiters.wait_for_server_status(servers_client,
                                       instance['id'], 'ACTIVE')

    def terminate_instance(self, instance, servers_client=None):
        if servers_client is None:
            servers_client = self.os_primary.servers_client

        node = self.get_node(instance_id=instance['id'])
        LOG.info("Deleting server %s (node=%s)", instance['id'], node['uuid'])
        servers_client.delete_server(instance['id'])
        LOG.info("Waiting for node %s to power off", node['uuid'])
        self.wait_power_state(node['uuid'],
                              BaremetalPowerStates.POWER_OFF)
        LOG.info("Node %s powered off", node['uuid'])
        LOG.info("Waiting for node %s to reach NOSTATE or AVAILABLE "
                 "provision state", node['uuid'])
        self.wait_provisioning_state(
            node['uuid'],
            [BaremetalProvisionStates.NOSTATE,
             BaremetalProvisionStates.AVAILABLE],
            timeout=CONF.baremetal.unprovision_timeout,
            interval=45)
        LOG.info("Node %s deprovisioned successfully", node['uuid'])

    def rescue_instance(self, instance, node, server_ip,
                        servers_client=None):
        """Rescue the instance, verify we can ping and SSH."""
        if servers_client is None:
            servers_client = self.os_primary.servers_client

        LOG.info("Starting rescue operation for instance %s", instance['id'])
        rescuing_instance = servers_client.rescue_server(instance['id'])
        rescue_password = rescuing_instance['adminPass']

        LOG.info("Waiting for node %s to reach RESCUE provision state",
                 node['uuid'])
        self.wait_provisioning_state(
            node['uuid'],
            BaremetalProvisionStates.RESCUE,
            timeout=CONF.baremetal.rescue_timeout)
        LOG.info("Node %s is in RESCUE provision state", node['uuid'])
        LOG.info("Waiting for server %s to reach RESCUE status",
                 instance['id'])
        waiters.wait_for_server_status(servers_client,
                                       instance['id'], 'RESCUE')
        LOG.info("Server %s is in RESCUE status", instance['id'])
        # Ping server ip
        LOG.info("Verifying ping to rescue instance at %s", server_ip)
        self.assertTrue(self.ping_ip_address(server_ip))
        # Open ssh connection to server
        LOG.info("Establishing SSH connection to rescue instance at %s",
                 server_ip)
        linux_client = remote_client.RemoteClient(
            server_ip,
            'rescue',
            password=rescue_password,
            server=self.instance,
            servers_client=servers_client,
            ssh_timeout=CONF.baremetal.rescue_timeout,
            ssh_allow_agent=False)
        linux_client.validate_authentication()
        LOG.info("Rescue instance SSH authentication successful")

    def unrescue_instance(self, instance, node, server_ip,
                          servers_client=None):
        if servers_client is None:
            servers_client = self.os_primary.servers_client
        LOG.info("Starting unrescue operation for instance %s", instance['id'])
        self.os_primary.servers_client.unrescue_server(instance['id'])
        LOG.info("Waiting for node %s to return to ACTIVE provision state",
                 node['uuid'])
        self.wait_provisioning_state(
            node['uuid'],
            BaremetalProvisionStates.ACTIVE,
            timeout=CONF.baremetal.unrescue_timeout)
        LOG.info("Node %s returned to ACTIVE provision state", node['uuid'])
        LOG.info("Waiting for server %s to return to ACTIVE status",
                 instance['id'])
        waiters.wait_for_server_status(servers_client,
                                       instance['id'], 'ACTIVE')
        LOG.info("Server %s returned to ACTIVE status", instance['id'])
        # Verify server connection
        LOG.info("Verifying server connectivity after unrescue")
        self.get_remote_client(server_ip, server=instance)
        LOG.info("Unrescue operation completed successfully")

    def wait_for_ssh(self, ip_address,
                     username=None,
                     private_key=None,
                     server=None,
                     timeout=60,
                     delay=10):
        def _wait_ssh():
            try:
                self.get_remote_client(ip_address, username, private_key,
                                       server=server)
            except Exception:
                LOG.debug("Failed to get ssh client for %s", ip_address,
                          exc_info=True)
                return False
            return True

        res = test_utils.call_until_true(_wait_ssh, timeout, delay)
        self.assertTrue(res, f"Failed to wait for ssh on {ip_address}")

    def check_vm_connectivity(self,
                              ip_address,
                              username=None,
                              private_key=None,
                              should_connect=True,
                              extra_msg="",
                              server=None,
                              mtu=None):
        # NOTE(vsaienko): it may take some time to boot VM and initialize
        # ssh by cloud init. Wait for SSH can pass authentication before
        # checking connectivity.
        if should_connect:
            LOG.info("Waiting for SSH to become available on %s", ip_address)
            self.wait_for_ssh(ip_address=ip_address, username=username,
                              private_key=private_key, server=server)
            LOG.info("SSH is now available on %s", ip_address)
        super().check_vm_connectivity(ip_address=ip_address,
                                      username=username,
                                      private_key=private_key,
                                      should_connect=should_connect,
                                      extra_msg=extra_msg,
                                      server=server,
                                      mtu=mtu)
