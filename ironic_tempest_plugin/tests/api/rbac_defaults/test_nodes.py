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

from tempest import config
# from tempest.lib.common import rest_client
# from tempest.lib.common.utils import data_utils
# from tempest.lib import decorators
from tempest.lib import decorators
from tempest.lib import exceptions as lib_exc

from ironic_tempest_plugin.common import waiters
from ironic_tempest_plugin.tests.api import base

CONF = config.CONF


class TestNodeProjectReader(base.BaseBaremetalRBACTest):
    """Tests for baremetal nodes with a tempest project reader."""

    credentials = ['system_admin', 'project_reader']

    def setUp(self):
        super(TestNodeProjectReader, self).setUp()

        self.client = self.os_system_admin.baremetal.BaremetalClient()
        self.reader_client = self.os_project_reader.baremetal.BaremetalClient()
        _, self.chassis = self.create_chassis()
        # Bare node, no inherent permissions by default for project readers.
        _, self.node = self.create_node(self.chassis['uuid'],
                                        network_interface='noop',
                                        deploy_interface='fake')

    # Default policy is:
    # ('role:reader and '
    #  '(project_id:%(node.owner)s or project_id:%(node.lessee)s)')

    @decorators.idempotent_id('7b3dc98a-78b0-4532-9a0e-242592fd90cb')
    def test_reader_cannot_create_node(self):
        try:
            resp, body = self.reader_client.create_node(self.chassis['uuid'])
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('535a4d91-2d3d-4476-a3ae-3e88012e7adb')
    def test_reader_cannot_get_node(self):
        """Reader cannot get node

        baremetal:node:list
        """
        try:
            resp, body = self.reader_client.show_node(self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('609348a6-1bce-40cb-abbb-f49a1ad0c10c')
    def test_reader_list_is_empty(self):
        """Expected default for no lessee or owner rights is an empty list.

        baremetal:node:list and baremetal:node:list_all
        """
        resp, body = self.reader_client.list_nodes()
        self.assertEqual(0, len(body['nodes']))

    @decorators.idempotent_id('c985c1da-37d9-4462-bc32-9c128fb613f6')
    def test_reader_cannot_update_node(self):
        """Reader cannot update node

        baremetal:node:update
        """
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('0788eadd-b5bf-461f-bbe7-00c00edc8593')
    def test_reader_cannot_update_node_driver_info(self):
        """Reader cannot update node driver_info

        baremetal:node:update:driver_info
        """
        patch = [{'path': '/driver_info/ipmi_username', 'op': 'replace',
                  'value': 'foo_user'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('668505e2-d0c1-4aef-8de8-90d1e9ec80c3')
    def test_reader_cannot_update_node_properties(self):
        """Reader cannot update node properties

        baremetal:node:update:properties
        """
        new_p = {'cpu_arch': 'arm64', 'cpus': '1', 'local_gb': '10000',
                 'memory_mb': '12300'}
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        properties=new_p)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('ec2778f6-3fd9-44ad-8a7d-73e5823b5d96')
    def test_reader_cannot_update_node_chassis_uuid(self):
        """Reader cannot update node chassis uuid

        baremetal:node:update:chassis_uuid
        """
        patch = [{'path': '/chassis_uuid', 'op': 'replace',
                  'value': 'new_chassis_uuid'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('3fee8c80-7343-4fae-82ee-30e4f4f4cc02')
    def test_reader_cannot_update_node_instance_uuid(self):
        """Reader cannot update node instance uuid

        baremetal:node:update:instance_uuid
        """
        patch = [{'path': '/instance_uuid', 'op': 'replace',
                  'value': 'new_instance_uuid'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('8b2d15c1-e986-4f52-b1b7-cdc763b39461')
    def test_reader_cannot_update_node_lessee(self):
        """Reader cannot update node lessee

        baremetal:node:update:lessee
        """
        patch = [{'path': '/lessee', 'op': 'replace',
                  'value': 'new_lessee'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('f8f16c72-131b-4cdf-90b2-72fbbc2d6708')
    def test_reader_cannot_update_node_owner(self):
        """Reader cannot update node owner

        baremetal:node:update:owner
        """
        patch = [{'path': '/owner', 'op': 'replace',
                  'value': 'new_owner'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('a675765d-b00c-41ab-a6d7-b173db97772d')
    def test_reader_cannot_update_node_driver_interfaces(self):
        """Reader cannot update node driver interfaces

        baremetal:node:update:driver_interfaces
        """
        patch = [{'path': '/driver', 'op': 'replace', 'value': 'ipmi'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('2740d295-57c6-4614-a5cb-340a2b653337')
    def test_reader_cannot_update_node_network_data(self):
        """Reader cannot update node network data

        baremetal:node:update:network_data
        """
        new_net_data = {'networks': [], 'services': [], 'links': []}
        patch = [{'path': '/network_data', 'op': 'replace',
                  'value': new_net_data}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('d2cc6301-8b64-461a-ba68-58a777c41fe6')
    def test_reader_cannot_update_node_conductor_group(self):
        """Reader cannot update node conductor group

        baremetal:node:update:conductor_group
        """
        patch = [{'path': '/conductor_group', 'op': 'replace',
                  'value': 'new_group'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('9696532c-1120-4677-9d22-052c0960ea05')
    def test_reader_cannot_update_node_name(self):
        """Reader cannot update node name

        baremetal:node:update:name
        """
        patch = [{'path': '/name', 'op': 'replace', 'value': 'new_name'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('f8567ff3-9218-4296-98ec-0823d86a7be7')
    def test_reader_cannot_update_node_retired(self):
        """Reader cannot update node retired

        baremetal:node:update:retired
        """
        patch = [{'path': '/retired', 'op': 'replace', 'value': True}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('9a4bdf51-2580-48a7-a748-781d37b3a792')
    def test_reader_cannot_update_node_extra(self):
        """Reader cannot update node extra

        baremetal:node:update:extra
        """
        patch = [{'path': '/extra', 'op': 'replace',
                  'value': {'extra': 'extra'}}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('71bcfd48-3d7c-473b-a909-f6e63fe931ff')
    def test_reader_cannot_update_instance_info(self):
        """Reader cannot update node instance info

        baremetal:node:update:instance_info
        """
        patch = [{'path': '/instance_info', 'op': 'replace',
                  'value': {'display_name': 'new_display_name'}}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('82e92d76-9d61-4aff-b75e-acc04acb4ea3')
    def test_reader_cannot_update_owner_provisioned(self):
        """Reader cannot update node owner provisioned

        baremetal:node:update_owner_provisioned
        """
        provision_states_list = ['manage', 'provide', 'active']
        target_states_list = ['manageable', 'available', 'active']
        for (provision_state, target_state) in zip(provision_states_list,
                                                   target_states_list):
            self.client.set_node_provision_state(self.node['uuid'],
                                                 provision_state)
            waiters.wait_for_bm_node_status(self.client, self.node['uuid'],
                                            attr='provision_state',
                                            status=target_state, timeout=10)

        patch = [{'path': '/owner', 'op': 'replace',
                  'value': {'display_name': 'new_owner'}}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp
        finally:
            self.client.set_node_provision_state(self.node['uuid'],
                                                 'deleted')

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('d09000ca-cac9-4ddf-a7f1-e8440951cf44')
    def test_reader_cannot_delete_node(self):
        """Reader cannot delete node

        baremetal:node:delete
        """
        try:
            resp, body = self.reader_client.delete_node(self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('11bfaac1-8625-4d12-b1e5-ac2aa5ed091c')
    def test_reader_cannot_validate_node(self):
        """Reader cannot validate node

        baremetal:node:validate
        """
        try:
            resp, body = self.reader_client.validate_driver_interface(
                self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('8289c43d-ef03-450e-bc74-872fc0406704')
    def test_reader_cannot_set_maintenance(self):
        """Reader cannot set maintenance mode

        baremetal:node:set_maintenance
        """
        patch = [{'path': '/maintenance', 'op': 'replace', 'value': True}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('8d9b3631-dfdf-45f2-b7b4-4b12eb2d588e')
    def test_reader_cannot_unset_maintenance(self):
        """Reader cannot unset maintenance mode

        baremetal:node:clear_maintenance
        """
        patch = [{'path': '/maintenance', 'op': 'replace', 'value': False}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('3c4f2cb4-c02d-4265-9703-c94e06c18608')
    def test_reader_cannot_get_boot_device(self):
        """Reader cannot get boot device

        baremetal:node:get_boot_device
        """
        try:
            resp, body = self.reader_client.get_node_boot_device(
                self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('f08c5981-6299-45dd-bf6e-b8df4dcf149d')
    def test_reader_cannot_set_boot_device(self):
        """Reader cannot set boot device

        baremetal:node:set_boot_device
        """
        try:
            resp, body = self.reader_client.set_node_boot_device(
                self.node['uuid'], 'pxe')
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('66903bbd-b80c-46b7-9920-7c2d0ce44509')
    def test_reader_cannot_get_indicator_state(self):
        """Reader cannot get indicator state

        baremetal:node:get_indicator_state
        """
        try:
            resp, body = self.reader_client.get_node_indicator_state(
                self.node['uuid'], 'system', 'led')
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('20bfc23c-1449-43e6-8a85-566ab508d9b8')
    def test_reader_cannot_set_indicator_state(self):
        """Reader cannot set indicator state

        baremetal:node:set_indicator_state
        """
        try:
            resp, body = self.reader_client.set_node_indicator_state(
                self.node['uuid'], 'system', 'led', 'BLINKING')
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('ebabdd62-5e18-47bf-8023-0c59abcdda73')
    def test_reader_cannot_inject_nmi(self):
        """Reader cannot inject NMI

        baremetal:node:inject_nmi
        """
        try:
            resp, body = self.reader_client._put_request(
                '/v1/nodes/%s/management/inject_nmi' % self.node['uuid'], {})
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('013d8299-64e4-48b4-8102-a1b72a622b84')
    def test_reader_cannot_get_states(self):
        """Reader cannot list the states of the node

        baremetal:node:get_states
        """
        try:
            resp, body = self.reader_client.list_nodestates(self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('1a569300-35fc-4fb1-9fe3-9fe5701e2b07')
    def test_reader_cannot_set_power_state(self):
        """Reader cannot set power state

        baremetal:node:set_power_state
        """
        try:
            resp, body = self.reader_client.set_node_power_state(
                self.node['uuid'], 'off')
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('60ef1e7d-5cc7-4971-9c79-2fb9b92d95d5')
    def test_reader_cannot_set_boot_mode(self):
        """Reader cannot set boot mode

        baremetal:node:set_boot_mode
        """
        try:
            resp, body = self.reader_client.set_node_state(
                self.node['uuid'], 'boot_mode', 'uefi')
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('395b0d3d-bca6-4580-a4a2-74f5b608d86a')
    def test_reader_cannot_set_secure_boot(self):
        """Reader cannot set secure boot

        baremetal:node:set_secure_boot
        """
        try:
            resp, body = self.reader_client.set_node_state(
                self.node['uuid'], 'secure_boot', True)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('1e9ade63-17ce-4205-9768-c43db3edf006')
    def test_reader_cannot_set_provision_state(self):
        """Reader cannot set provision state

        baremetal:node:set_provision_state
        """
        try:
            resp, body = self.reader_client.set_node_provision_state(
                self.node['uuid'], 'manage')
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('92c5b3ac-c40c-444f-8d70-abe055197308')
    def test_reader_cannot_set_raid_state(self):
        """Reader cannot set raid state

        baremetal:node:set_raid_state
        """
        try:
            resp, body = self.reader_client.set_node_state(
                self.node['uuid'], 'target_raid_config', {'raid': 'config'})
        except lib_exc.UnexpectedResponseCode as e:
            resp = e.resp

        self.assertEqual(405, resp.status)

    @decorators.idempotent_id('bafe3420-ba3e-4435-aa77-ea2661666d8e')
    def test_reader_cannot_get_console(self):
        """Reader cannot get console

        baremetal:node:get_console
        """
        try:
            resp, body = self.reader_client.get_console(self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('b88cfaf8-0eb3-46df-ac10-44c83510c1a8')
    def test_reader_cannot_set_console_state(self):
        """Reader cannot set console state

        baremetal:node:set_console_state
        """
        try:
            resp, body = self.reader_client.set_console_mode(
                self.node['uuid'], enabled=True)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('5cb91a87-f23e-42c4-aec5-400d3e404bd8')
    def test_reader_cannot_vif_list(self):
        """Reader cannot list vifs

        baremetal:node:vif:list
        """
        try:
            resp, body = self.reader_client.vif_list(self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('53168142-e5e0-49bf-aacf-89e0a342da6f')
    def test_reader_cannot_vif_attach(self):
        """Reader cannot attach vif

        baremetal:node:vif:attach
        """
        try:
            resp = self.reader_client.vif_attach(
                self.node['uuid'], 'vifid')
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('93ff478d-29e9-463f-bbe2-cd4a22427f36')
    def test_reader_cannot_vif_detach(self):
        """Reader cannot detach vif

        baremetal:node:vif:detach
        """
        try:
            resp, body = self.reader_client.vif_detach(
                self.node['uuid'], 'vifid')
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('196a221f-836d-4adb-89a1-3693c9c6597f')
    def test_reader_cannot_traits_list(self):
        """Reader cannot list traits

        baremetal:node:traits:list
        """
        try:
            resp, body = self.reader_client.list_node_traits(self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('088879b9-4f07-4da2-860f-0f09ebf30f42')
    def test_reader_cannot_traits_set(self):
        """Reader cannot set traits

        baremetal:node:traits:set
        """
        try:
            resp, body = self.reader_client.set_node_traits(
                self.node['uuid'], ['CUSTOM_TRAIT_A', 'CUSTOM_TRAIT_B'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('bf456573-4a90-4f5f-8cb9-b4bc15879aef')
    def test_reader_cannot_traits_delete(self):
        """Reader cannot delete traits

        baremetal:node:traits:delete
        """
        try:
            resp, body = self.reader_client.remove_node_traits(
                self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('f2b0a257-b628-435e-b4c2-f015aa64e122')
    def test_reader_cannot_bios_get(self):
        """Reader cannot get bios settings

        baremetal:node:bios:get
        """
        try:
            resp, body = self.reader_client.list_node_bios_settings(
                self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('4a6123d7-c839-4cf0-9a54-a34be52714c4')
    def test_reader_cannot_disable_cleaning(self):
        """Reader cannot disable automated node cleaning

        baremetal:node:disable_cleaning
        """
        patch = [{'path': '/automated_clean', 'op': 'replace', 'value': False}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('0b36484e-c80c-4c74-a67a-e108f859b56f')
    def test_reader_cannot_history_get(self):
        """Reader cannot list history entries for a node

        baremetal:node:history:get
        """
        try:
            resp, body = self.reader_client.list_node_history(
                self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('577eaffd-000d-4b2d-a222-121bd3310f0a')
    def test_reader_cannot_vendor_passthru(self):
        """Reader cannot list vendor-specific extensions

        baremetal:node:vendor_passthru
        """
        try:
            resp, body = self.reader_client.list_vendor_passthru_methods(
                self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('84f5eb06-12d2-4116-86fb-5fb79a1c42e3')
    def test_reader_cannot_ipa_heartbeat(self):
        """Reader cannot heartbeat

        baremetal:node:ipa_heartbeat
        """
        # TODO(hjensas)
        # try:
        #     resp, body = self.reader_client.ipa_heartbeat(
        #         self.node['uuid'], callback_url='http://foo/',
        #         agent_token=uuidutils.generate_uuid(), agent_version='1')
        # except lib_exc.BadRequest as e:
        #     resp = e.resp
        #
        # self.assertEqual(400, resp.status)
        pass


class TestNodeSystemReader(base.BaseBaremetalRBACTest):
    """Tests for baremetal nodes with a tempest system reader.

    All tests here must always expect *multiple* nodes visible, since
    this is a global reader role.

    https://opendev.org/openstack/ironic/src/branch/master/ironic/common/policy.py#L60
    """

    credentials = ['system_admin', 'system_reader']

    def setUp(self):
        super(TestNodeSystemReader, self).setUp()

        self.client = self.os_system_admin.baremetal.BaremetalClient()
        self.reader_client = self.os_system_reader.baremetal.BaremetalClient()
        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(self.chassis['uuid'],
                                        network_interface='noop',
                                        deploy_interface='fake')

    @decorators.idempotent_id('bdfcff67-0f5d-4ec6-b526-c6af10365193')
    def test_reader_cannot_create_node(self):
        """Reader cannot create node

        baremetal:node:create
        """
        try:
            resp, body = self.reader_client.create_node(self.chassis['uuid'])
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('f53dbbd2-edd6-4b68-a354-1037d63016e4')
    def test_reader_can_get_node(self):
        """Reader can get node

        baremetal:node:??get??list??
        """
        resp, body = self.reader_client.show_node(self.node['uuid'])
        self.assertEqual(200, resp.status)

    @decorators.idempotent_id('e87698e4-d14f-4c1b-8beb-9a93a62f10e3')
    def test_reader_list_is_not_empty(self):
        """List nodes return all nodes

        baremetal:node:list and baremetal:node:list_all
        """
        resp, body = self.reader_client.list_nodes()
        self.assertGreater(len(body['nodes']), 0)

    @decorators.idempotent_id('6725e196-212a-4c49-aded-480492d3cf6f')
    def test_reader_cannot_update_node(self):
        """Reader cannot update node

        baremetal:node:update
        """
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'])
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('657abb85-4c58-44c4-b6f4-94e5a6b1e058')
    def test_reader_cannot_update_node_driver_info(self):
        """Reader cannot update node driver_info

        baremetal:node:update:driver_info
        """
        patch = [{'path': '/driver_info/ipmi_username', 'op': 'replace',
                  'value': 'foo_user'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('ad34c66a-4b35-4b17-866b-efa6dcdd752f')
    def test_reader_cannot_update_node_properties(self):
        """Reader cannot update node properties

        baremetal:node:update:properties
        """
        new_p = {'cpu_arch': 'arm64', 'cpus': '1', 'local_gb': '10000',
                 'memory_mb': '12300'}
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        properties=new_p)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('61130448-c452-4a0d-b625-6fe5319d78d1')
    def test_reader_cannot_update_node_chassis_uuid(self):
        """Reader cannot update node chassis uuid

        baremetal:node:update:chassis_uuid
        """
        patch = [{'path': '/chassis_uuid', 'op': 'replace',
                  'value': 'new_chassis_uuid'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('52f8521f-ff38-44fd-b98a-492071f26bb0')
    def test_reader_cannot_update_node_instance_uuid(self):
        """Reader cannot update node instance uuid

        baremetal:node:update:instance_uuid
        """
        patch = [{'path': '/instance_uuid', 'op': 'replace',
                  'value': 'new_instance_uuid'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('1c8be277-2ba5-4c03-9b28-2f5c973668fd')
    def test_reader_cannot_update_node_lessee(self):
        """Reader cannot update node lessee

        baremetal:node:update:lessee
        """
        patch = [{'path': '/lessee', 'op': 'replace',
                  'value': 'new_lessee'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('732d1f74-d05a-42ed-81ad-8196eb1229f8')
    def test_reader_cannot_update_node_owner(self):
        """Reader cannot update node owner

        baremetal:node:update:owner
        """
        patch = [{'path': '/owner', 'op': 'replace',
                  'value': 'new_owner'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('5d79c6a3-1d1b-407a-8594-eea68e60e9ac')
    def test_reader_cannot_update_node_driver_interfaces(self):
        """Reader cannot update node driver interfaces

        baremetal:node:update:driver_interfaces
        """
        patch = [{'path': '/driver', 'op': 'replace', 'value': 'ipmi'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('d992a8e1-db0f-4598-91ed-2acdc1f4575a')
    def test_reader_cannot_update_node_network_data(self):
        """Reader cannot update node network data

        baremetal:node:update:network_data
        """
        new_net_data = {'networks': [], 'services': [], 'links': []}
        patch = [{'path': '/network_data', 'op': 'replace',
                  'value': new_net_data}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('ba0f1110-f2e8-4d1a-beb1-f0c075159914')
    def test_reader_cannot_update_node_conductor_group(self):
        """Reader cannot update node conductor group

        baremetal:node:update:conductor_group
        """
        patch = [{'path': '/conductor_group', 'op': 'replace',
                  'value': 'new_group'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('4cfbc83b-d235-4ca4-b308-ddb67b8724bf')
    def test_reader_cannot_update_node_name(self):
        """Reader cannot update node name

        baremetal:node:update:name
        """
        patch = [{'path': '/name', 'op': 'replace', 'value': 'new_name'}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('17023ed8-46c8-45a1-9b9f-f25bd43b1daa')
    def test_reader_cannot_update_node_retired(self):
        """Reader cannot update node retired

        baremetal:node:update:retired
        """
        patch = [{'path': '/retired', 'op': 'replace', 'value': True}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('c8641c62-1952-4871-96f1-8b206a4c8638')
    def test_reader_cannot_update_node_extra(self):
        """Reader cannot update node extra

        baremetal:node:update:extra
        """
        patch = [{'path': '/extra', 'op': 'replace',
                  'value': {'extra': 'extra'}}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('5ab8d6d3-c6b7-4bc8-9515-e091bb627896')
    def test_reader_cannot_update_instance_info(self):
        """Reader cannot update node instance info

        baremetal:node:update:instance_info
        """
        patch = [{'path': '/instance_info', 'op': 'replace',
                  'value': {'display_name': 'new_display_name'}}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('329ab323-a241-4e7f-a975-114f68c4d328')
    def test_reader_cannot_update_owner_provisioned(self):
        """Reader cannot update node owner provisioned

        baremetal:node:update_owner_provisioned
        """
        provision_states_list = ['manage', 'provide', 'active']
        target_states_list = ['manageable', 'available', 'active']
        for (provision_state, target_state) in zip(provision_states_list,
                                                   target_states_list):
            self.client.set_node_provision_state(self.node['uuid'],
                                                 provision_state)
            waiters.wait_for_bm_node_status(self.client, self.node['uuid'],
                                            attr='provision_state',
                                            status=target_state, timeout=10)

        patch = [{'path': '/owner', 'op': 'replace',
                  'value': {'display_name': 'new_owner'}}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp
        finally:
            self.client.set_node_provision_state(self.node['uuid'],
                                                 'deleted')

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('c089450e-4963-4e16-acca-cbd78014492e')
    def test_reader_cannot_delete_node(self):
        """Reader cannot delete node

        baremetal:node:delete
        """
        try:
            resp, body = self.reader_client.delete_node(self.node['uuid'])
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('1fbd70c7-5cd8-4fea-aabc-77b77e4f4ab5')
    def test_reader_cannot_validate_node(self):
        """Reader cannot validate node

        baremetal:node:validate
        """
        try:
            resp, body = self.reader_client.validate_driver_interface(
                self.node['uuid'])
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('53c29853-92e5-46d6-b0d3-7cd3c8854058')
    def test_reader_cannot_set_maintenance(self):
        """Reader cannot set maintenance mode

        baremetal:node:set_maintenance
        """
        patch = [{'path': '/maintenance', 'op': 'replace', 'value': True}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('84580b3b-e79a-4a17-bec4-3b2ee782c573')
    def test_reader_cannot_unset_maintenance(self):
        """Reader cannot unset maintenance mode

        baremetal:node:clear_maintenance
        """
        patch = [{'path': '/maintenance', 'op': 'replace', 'value': False}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('c68b7ca4-5760-4e41-b8cb-7d9a1ca51e92')
    def test_reader_cannot_get_boot_device(self):
        """Reader cannot get boot device

        baremetal:node:get_boot_device
        """
        try:
            resp, body = self.reader_client.get_node_boot_device(
                self.node['uuid'])
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('b9151e96-3202-44dd-aee2-059bd73c2e6b')
    def test_reader_cannot_set_boot_device(self):
        """Reader cannot set boot device

        baremetal:node:set_boot_device
        """
        try:
            resp, body = self.reader_client.set_node_boot_device(
                self.node['uuid'], 'pxe')
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('6cda3e1b-f58d-48ae-9aef-766853d3a41e')
    def test_reader_can_get_indicator_state(self):
        """Reader can get indicator state

        baremetal:node:get_indicator_state
        """
        resp, body = self.reader_client.get_node_indicator_state(
            self.node['uuid'], 'system', 'led')
        self.assertEqual(200, resp.status)

    @decorators.idempotent_id('ce31bb94-4e48-41e2-97d0-636130ebf613')
    def test_reader_cannot_set_indicator_state(self):
        """Reader cannot set indicator state

        baremetal:node:set_indicator_state
        """
        try:
            resp, body = self.reader_client.set_node_indicator_state(
                self.node['uuid'], 'system', 'led', 'BLINKING')
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('d2ea852f-54a3-4598-90b6-2ddb3ce564c0')
    def test_reader_cannot_inject_nmi(self):
        """Reader cannot inject NMI

        baremetal:node:inject_nmi
        """
        try:
            resp, body = self.reader_client._put_request(
                '/v1/nodes/%s/management/inject_nmi' % self.node['uuid'], {})
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('57249072-fe5e-44aa-9724-d70064d02e9f')
    def test_reader_can_get_states(self):
        """Reader can list the states of the node

        baremetal:node:get_states
        """
        resp, body = self.reader_client.list_nodestates(self.node['uuid'])
        self.assertEqual(200, resp.status)

    @decorators.idempotent_id('77e144b4-f53c-40d1-b814-d50fb6d7998f')
    def test_reader_cannot_set_power_state(self):
        """Reader cannot set power state

        baremetal:node:set_power_state
        """
        try:
            resp, body = self.reader_client.set_node_power_state(
                self.node['uuid'], 'off')
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('722015c4-b4f4-4285-aae2-a0c071a4fa83')
    def test_reader_cannot_set_boot_mode(self):
        """Reader cannot set boot mode

        baremetal:node:set_boot_mode
        """
        try:
            resp, body = self.reader_client.set_node_state(
                self.node['uuid'], 'boot_mode', 'uefi')
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('581ff0ae-27e2-4db0-a738-f77412943e93')
    def test_reader_cannot_set_secure_boot(self):
        """Reader cannot set secure boot

        baremetal:node:set_secure_boot
        """
        try:
            resp, body = self.reader_client.set_node_state(
                self.node['uuid'], 'secure_boot', True)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('64866811-b5f5-4153-a5ad-7ac6f8c13c29')
    def test_reader_cannot_set_provision_state(self):
        """Reader cannot set provision state

        baremetal:node:set_provision_state
        """
        try:
            resp, body = self.reader_client.set_node_provision_state(
                self.node['uuid'], 'manage')
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('a5b23022-4022-4e6c-96dd-329f7f7537d6')
    def test_reader_cannot_set_raid_state(self):
        """Reader cannot set raid state

        baremetal:node:set_raid_state
        """
        try:
            resp, body = self.reader_client.set_node_state(
                self.node['uuid'], 'target_raid_config', {'raid': 'config'})
        except lib_exc.UnexpectedResponseCode as e:
            resp = e.resp

        self.assertEqual(405, resp.status)

    @decorators.idempotent_id('3c318def-e4cc-499c-bc3f-17cdd7d67723')
    def test_reader_cannot_get_console(self):
        """Reader cannot get console

        baremetal:node:get_console
        """
        try:
            resp, body = self.reader_client.get_console(self.node['uuid'])
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('72487231-d950-4b65-8977-2e836f331c5e')
    def test_reader_cannot_set_console_state(self):
        """Reader cannot set console state

        baremetal:node:set_console_state
        """
        try:
            resp, body = self.reader_client.set_console_mode(
                self.node['uuid'], enabled=True)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('8fba2162-bb68-4ac4-8f53-19867f65a57e')
    def test_reader_can_vif_list(self):
        """Reader can list vifs

        baremetal:node:vif:list
        """
        resp, body = self.reader_client.vif_list(self.node['uuid'])
        self.assertEqual(200, resp.status)

    @decorators.idempotent_id('58b6de06-fad3-4acc-b0bf-fb566de1e1a0')
    def test_reader_cannot_vif_attach(self):
        """Reader cannot attach vif

        baremetal:node:vif:attach
        """
        try:
            resp = self.reader_client.vif_attach(
                self.node['uuid'], 'vifid')
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('7aab31e0-4572-4282-8c6f-77ebc2be903f')
    def test_reader_cannot_vif_detach(self):
        """Reader cannot detach vif

        baremetal:node:vif:detach
        """
        try:
            resp, body = self.reader_client.vif_detach(
                self.node['uuid'], 'vifid')
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('65894a75-95d9-4ee4-a1eb-0bde6624f8e7')
    def test_reader_can_traits_list(self):
        """Reader can list traits

        baremetal:node:traits:list
        """
        resp, body = self.reader_client.list_node_traits(self.node['uuid'])
        self.assertEqual(200, resp.status)

    @decorators.idempotent_id('c616e9d1-6bd8-474d-9f07-c176f240b985')
    def test_reader_cannot_traits_set(self):
        """Reader cannot set traits

        baremetal:node:traits:set
        """
        try:
            resp, body = self.reader_client.set_node_traits(
                self.node['uuid'], ['CUSTOM_TRAIT_A', 'CUSTOM_TRAIT_B'])
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('62fcb4e8-22b1-4ffe-b21a-7c188ccd5c06')
    def test_reader_cannot_traits_delete(self):
        """Reader cannot delete traits

        baremetal:node:traits:delete
        """
        try:
            resp, body = self.reader_client.remove_node_traits(
                self.node['uuid'])
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('10b31aaa-4fe2-4987-97a9-653cfe2d82f1')
    def test_reader_can_bios_get(self):
        """Reader can get bios settings

        baremetal:node:bios:get
        """
        resp, body = self.reader_client.list_node_bios_settings(
            self.node['uuid'])
        self.assertEqual(200, resp.status)

    @decorators.idempotent_id('70ef3c3e-23f8-4740-b6a9-00aa40ff188d')
    def test_reader_cannot_disable_cleaning(self):
        """Reader cannot disable automated node cleaning

        baremetal:node:disable_cleaning
        """
        patch = [{'path': '/automated_clean', 'op': 'replace', 'value': False}]
        try:
            resp, body = self.reader_client.update_node(self.node['uuid'],
                                                        patch=patch)
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('6c29d659-68f4-43ca-ae45-2c98330db144')
    def test_reader_cannot_history_get(self):
        """Reader cannot list history entries for a node

        baremetal:node:history:get
        """
        try:
            resp, body = self.reader_client.list_node_history(
                self.node['uuid'])
        except lib_exc.NotFound as e:
            resp = e.resp

        self.assertEqual(404, resp.status)

    @decorators.idempotent_id('546dd893-a2e5-4986-837a-a1d50d68c9ca')
    def test_reader_cannot_vendor_passthru(self):
        """Reader cannot list vendor-specific extensions

        baremetal:node:vendor_passthru
        """
        try:
            resp, body = self.reader_client.list_vendor_passthru_methods(
                self.node['uuid'])
        except lib_exc.Forbidden as e:
            resp = e.resp

        self.assertEqual(403, resp.status)

    @decorators.idempotent_id('250c0273-a35e-4d16-ba9e-d6a0b3935ae6')
    def test_reader_cannot_ipa_heartbeat(self):
        """Reader cannot heartbeat

        baremetal:node:ipa_heartbeat
        """
        # TODO(hjensas)
        pass
