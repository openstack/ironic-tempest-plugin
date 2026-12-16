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


from oslo_utils import uuidutils
from tempest.common import compute
from tempest import config
from tempest.lib.common.utils import data_utils
from tempest.lib import decorators
from tempest.lib import exceptions as lib_exc

from ironic_tempest_plugin.common import waiters
from ironic_tempest_plugin.tests.api.admin import api_microversion_fixture
from ironic_tempest_plugin.tests.api import base

CONF = config.CONF


class TestNodes(base.BaseBaremetalTest):
    """Tests for baremetal nodes."""

    def setUp(self):
        super(TestNodes, self).setUp()

        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(self.chassis['uuid'])

    def _associate_node_with_instance(self):
        self.client.set_node_power_state(self.node['uuid'], 'power off')
        waiters.wait_for_bm_node_status(self.client, self.node['uuid'],
                                        'power_state', 'power off')
        instance_uuid = data_utils.rand_uuid()
        self.client.update_node(self.node['uuid'],
                                instance_uuid=instance_uuid)
        self.addCleanup(self.client.update_node,
                        uuid=self.node['uuid'], instance_uuid=None)
        return instance_uuid

    @decorators.idempotent_id('4e939eb2-8a69-4e84-8652-6fffcbc9db8f')
    def test_create_node(self):
        params = {'cpu_arch': 'x86_64',
                  'cpus': '12',
                  'local_gb': '10',
                  'memory_mb': '1024'}

        _, body = self.create_node(self.chassis['uuid'], **params)
        self._assertExpected(params, body['properties'])

    @decorators.idempotent_id('9ade60a4-505e-4259-9ec4-71352cbbaf47')
    def test_delete_node(self):
        _, node = self.create_node(self.chassis['uuid'])

        self.delete_node(node['uuid'])

        self.assertRaises(lib_exc.NotFound, self.client.show_node,
                          node['uuid'])

    @decorators.idempotent_id('55451300-057c-4ecf-8255-ba42a83d3a03')
    def test_show_node(self):
        _, loaded_node = self.client.show_node(self.node['uuid'])
        self._assertExpected(self.node, loaded_node)

    @decorators.idempotent_id('1ae929fe-248d-4bd2-9176-0ce98d4a6b46')
    def test_list_nodes(self):
        _, body = self.client.list_nodes()
        self.assertIn(self.node['uuid'],
                      [i['uuid'] for i in body['nodes']])

    @decorators.idempotent_id('85b1f6e0-57fd-424c-aeff-c3422920556f')
    def test_list_nodes_association(self):
        _, body = self.client.list_nodes(associated=True)
        self.assertNotIn(self.node['uuid'],
                         [n['uuid'] for n in body['nodes']])

        self._associate_node_with_instance()

        _, body = self.client.list_nodes(associated=True)
        self.assertIn(self.node['uuid'], [n['uuid'] for n in body['nodes']])

        _, body = self.client.list_nodes(associated=False)
        self.assertNotIn(self.node['uuid'], [n['uuid'] for n in body['nodes']])

    @decorators.idempotent_id('18c4ebd8-f83a-4df7-9653-9fb33a329730')
    def test_node_port_list(self):
        _, port = self.create_port(self.node['uuid'],
                                   data_utils.rand_mac_address())
        _, body = self.client.list_node_ports(self.node['uuid'])
        self.assertIn(port['uuid'],
                      [p['uuid'] for p in body['ports']])

    @decorators.idempotent_id('78c4ebd8-f83a-4df7-9653-9fb33a329730')
    def test_node_ports_detail(self):
        _, port = self.create_port(self.node['uuid'],
                                   data_utils.rand_mac_address())
        _, body = self.client.list_node_ports_detail(self.node['uuid'])
        self.assertIn(port['uuid'],
                      [p['uuid'] for p in body['ports']])
        self.assertIn(port['node_uuid'],
                      [p['node_uuid'] for p in body['ports']])
        self.assertIn(port['address'],
                      [p['address'] for p in body['ports']])

    @decorators.idempotent_id('72591acb-f215-49db-8395-710d14eb86ab')
    def test_node_port_list_no_ports(self):
        _, node = self.create_node(self.chassis['uuid'])
        _, body = self.client.list_node_ports(node['uuid'])
        self.assertEmpty(body['ports'])

    @decorators.idempotent_id('4fed270a-677a-4d19-be87-fd38ae490320')
    def test_update_node(self):
        props = {'cpu_arch': 'x86_64',
                 'cpus': '12',
                 'local_gb': '10',
                 'memory_mb': '128'}

        _, node = self.create_node(self.chassis['uuid'], **props)

        new_p = {'cpu_arch': 'arm64',
                 'cpus': '1',
                 'local_gb': '10000',
                 'memory_mb': '12300'}

        _, body = self.client.update_node(node['uuid'], properties=new_p)
        _, node = self.client.show_node(node['uuid'])
        self._assertExpected(new_p, node['properties'])

    @decorators.idempotent_id('cbf1f515-5f4b-4e49-945c-86bcaccfeb1d')
    def test_validate_driver_interface(self):
        _, body = self.client.validate_driver_interface(self.node['uuid'])
        core_interfaces = ['power', 'deploy']
        for interface in core_interfaces:
            self.assertIn(interface, body)

    @decorators.idempotent_id('5519371c-26a2-46e9-aa1a-f74226e9d71f')
    def test_set_node_boot_device(self):
        self.client.set_node_boot_device(self.node['uuid'], 'pxe')

    @decorators.idempotent_id('9ea73775-f578-40b9-bc34-efc639c4f21f')
    def test_get_node_boot_device(self):
        body = self.client.get_node_boot_device(self.node['uuid'])
        self.assertIn('boot_device', body)
        self.assertIn('persistent', body)
        self.assertIsInstance(body['boot_device'], str)
        self.assertIsInstance(body['persistent'], bool)

    @decorators.idempotent_id('3622bc6f-3589-4bc2-89f3-50419c66b133')
    def test_get_node_supported_boot_devices(self):
        body = self.client.get_node_supported_boot_devices(self.node['uuid'])
        self.assertIn('supported_boot_devices', body)
        self.assertIsInstance(body['supported_boot_devices'], list)

    @decorators.idempotent_id('f63b6288-1137-4426-8cfe-0d5b7eb87c06')
    def test_get_console(self):
        _, body = self.client.get_console(self.node['uuid'])
        con_info = ['console_enabled', 'console_info']
        for key in con_info:
            self.assertIn(key, body)

    @decorators.idempotent_id('80504575-9b21-4670-92d1-143b948f9437')
    def test_set_console_mode(self):
        self.client.set_console_mode(self.node['uuid'], True)
        waiters.wait_for_bm_node_status(self.client, self.node['uuid'],
                                        'console_enabled', True)

    @decorators.idempotent_id('b02a4f38-5e8b-44b2-aed2-a69a36ecfd69')
    def test_get_node_by_instance_uuid(self):
        instance_uuid = self._associate_node_with_instance()
        _, body = self.client.show_node_by_instance_uuid(instance_uuid)
        self.assertEqual(1, len(body['nodes']))
        self.assertIn(self.node['uuid'], [n['uuid'] for n in body['nodes']])

    @decorators.idempotent_id('b85af8c6-572b-4f20-815e-1cf31844b9f6')
    def test_fault_hidden(self):
        _, loaded_node = self.client.show_node(self.node['uuid'])
        self.assertNotIn('fault', loaded_node)

    @decorators.idempotent_id('e5470656-bb65-4173-be83-2df3fc9aed24')
    def test_conductor_hidden(self):
        _, loaded_node = self.client.show_node(self.node['uuid'])
        self.assertNotIn('conductor', loaded_node)

    @decorators.idempotent_id('5e7f4c54-8216-42d3-83cc-7bd776ffd16f')
    def test_description_hidden(self):
        _, loaded_node = self.client.show_node(self.node['uuid'])
        self.assertNotIn('description', loaded_node)


class TestNodesWithJsonExtSupport(base.BaseBaremetalTest):
    """Tests for baremetal nodes to validate appending .json extension to a

    node's `name` or `uuid` in API versions 1.90 and prior works.
    """

    max_microversion = '1.90'  # Max API version allowed for testing: 1.90
    min_microversion = '1.90'  # Min API version allowed for testing: 1.90

    def setUp(self):
        super(TestNodesWithJsonExtSupport, self).setUp()

        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(self.chassis['uuid'])

    @decorators.idempotent_id('2ffec2ec-3dca-4e4f-ac6c-dee7c44cdef5')
    def test_update_node_with_json(self):
        """Update a node while appending .json extension to its uuid"""
        props = {'cpu_arch': 'x86_64',
                 'cpus': '12',
                 'local_gb': '10',
                 'memory_mb': '128'}

        _, node = self.create_node(self.chassis['uuid'], **props)

        new_p = {'cpu_arch': 'arm64',
                 'cpus': '1',
                 'local_gb': '10000',
                 'memory_mb': '12300'}

        _, body = self.client.update_node('%s.json' % node['uuid'],
                                          properties=new_p)
        _, node = self.client.show_node(node['uuid'])
        self._assertExpected(new_p, node['properties'])

    @decorators.idempotent_id('4c376a23-04b8-4fc8-955f-abc5668d34c3')
    def test_delete_node_with_json(self):
        """Delete a node while appending .json extension to its uuid"""
        _, node = self.create_node(self.chassis['uuid'])

        self.delete_node('%s.json' % node['uuid'])

        self.assertRaises(lib_exc.NotFound, self.client.show_node,
                          node['uuid'])

    @decorators.idempotent_id('bc1134aa-2950-409c-b91c-b2d85df9b065')
    def test_show_node_with_json(self):
        """Show a node while appending .json extension to its uuid"""
        _, loaded_node = self.client.show_node('%s.json' % self.node['uuid'])
        self._assertExpected(self.node, loaded_node)


class TestNodesWithoutJsonExtSupport(base.BaseBaremetalTest):
    """Tests for baremetal nodes to validate appending .json extension to a

    node's `name` or `uuid` in API versions later than 1.90 is disabled.
    """

    min_microversion = '1.91'  # Min API version allowed for testing: 1.91

    def setUp(self):
        super(TestNodesWithoutJsonExtSupport, self).setUp()

        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(self.chassis['uuid'])

    @decorators.idempotent_id('65505002-3ac7-4a07-9f66-2e3bcb0f5e95')
    def test_update_node_with_json(self):
        """Trying to update a node while appending .json extension 404s"""
        props = {'cpu_arch': 'x86_64',
                 'cpus': '12',
                 'local_gb': '10',
                 'memory_mb': '128'}

        _, node = self.create_node(self.chassis['uuid'], **props)

        new_p = {'cpu_arch': 'arm64',
                 'cpus': '1',
                 'local_gb': '10000',
                 'memory_mb': '12300'}

        self.assertRaises(lib_exc.NotFound, self.client.update_node,
                          '%s.json' % node['uuid'], properties=new_p)

    @decorators.idempotent_id('594160b6-a608-4024-98d1-818f75d2d895')
    def test_delete_node_with_json(self):
        """Trying to delete a node while appending .json extension 404s"""
        _, node = self.create_node(self.chassis['uuid'])
        self.assertRaises(lib_exc.NotFound, self.client.delete_node,
                          '%s.json' % node['uuid'])

    @decorators.idempotent_id('e83cd539-4d09-46d0-a448-365a219ca353')
    def test_show_node_with_json(self):
        """Trying to show a node while appending .json extension 404s"""

        self.assertRaises(lib_exc.NotFound, self.client.show_node,
                          '%s.json' % self.node['uuid'])


class TestNodesResourceClass(base.BaseBaremetalTest):

    min_microversion = '1.21'

    def setUp(self):
        super(TestNodesResourceClass, self).setUp()
        self.useFixture(
            api_microversion_fixture.APIMicroversionFixture(
                TestNodesResourceClass.min_microversion)
        )
        _, self.chassis = self.create_chassis()
        self.resource_class = data_utils.rand_name(name='Resource_Class')
        _, self.node = self.create_node(
            self.chassis['uuid'], resource_class=self.resource_class)

    @decorators.idempotent_id('2a00340c-8152-4a61-9fc5-0b3cdefec258')
    def test_create_node_resource_class_long(self):
        """Create new node with specified longest name of resource class."""
        res_class_long_name = data_utils.arbitrary_string(80)
        _, body = self.create_node(
            self.chassis['uuid'],
            resource_class=res_class_long_name)
        self.assertEqual(res_class_long_name, body['resource_class'])

    @decorators.idempotent_id('142db00d-ac0f-415b-8da8-9095fbb561f7')
    def test_update_node_resource_class(self):
        """Update existing node with specified resource class."""
        new_res_class_name = data_utils.rand_name(name='Resource_Class')
        _, body = self.client.update_node(
            self.node['uuid'], resource_class=new_res_class_name)
        _, body = self.client.show_node(self.node['uuid'])
        self.assertEqual(new_res_class_name, body['resource_class'])

    @decorators.idempotent_id('73e6f7b5-3e51-49ea-af5b-146cd49f40ee')
    def test_show_node_resource_class(self):
        """Show resource class field of specified node."""
        _, body = self.client.show_node(self.node['uuid'])
        self.assertEqual(self.resource_class, body['resource_class'])

    @decorators.idempotent_id('f2bf4465-280c-4fdc-bbf7-fcf5188befa4')
    def test_list_nodes_resource_class(self):
        """List nodes of specified resource class only."""
        res_class = 'ResClass-{0}'.format(data_utils.rand_uuid())
        for node in range(3):
            _, body = self.create_node(
                self.chassis['uuid'], resource_class=res_class)

        _, body = self.client.list_nodes(resource_class=res_class)
        self.assertEqual(3, len([i['uuid'] for i in body['nodes']]))

    @decorators.idempotent_id('40733bad-bb79-445e-a094-530a44042995')
    def test_list_nodes_detail_resource_class(self):
        """Get detailed nodes list of specified resource class only."""
        res_class = 'ResClass-{0}'.format(data_utils.rand_uuid())
        for node in range(3):
            _, body = self.create_node(
                self.chassis['uuid'], resource_class=res_class)

        _, body = self.client.list_nodes_detail(resource_class=res_class)
        self.assertEqual(3, len([i['uuid'] for i in body['nodes']]))

        for node in body['nodes']:
            self.assertEqual(res_class, node['resource_class'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('e75136d4-0690-48a5-aef3-75040aee73ad')
    def test_create_node_resource_class_too_long(self):
        """Try to create a node with too long resource class name."""
        resource_class = data_utils.arbitrary_string(81)
        self.assertRaises(lib_exc.BadRequest, self.create_node,
                          self.chassis['uuid'], resource_class=resource_class)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('f0aeece4-8671-44ea-a482-b4047fc4cf74')
    def test_update_node_resource_class_too_long(self):
        """Try to update a node with too long resource class name."""
        resource_class = data_utils.arbitrary_string(81)
        self.assertRaises(lib_exc.BadRequest, self.client.update_node,
                          self.node['uuid'], resource_class=resource_class)


class TestNodesResourceClassOldApi(base.BaseBaremetalTest):

    def setUp(self):
        super(TestNodesResourceClassOldApi, self).setUp()
        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(self.chassis['uuid'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('2c364408-4746-4b3c-9821-20d47b57bdec')
    def test_create_node_resource_class_old_api(self):
        """Try to create a node with resource class using older api version."""
        resource_class = data_utils.arbitrary_string()
        self.assertRaises(lib_exc.NotAcceptable, self.create_node,
                          self.chassis['uuid'], resource_class=resource_class)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('666f3c1a-4922-4a3d-b6d9-dea7c74d30bc')
    def test_update_node_resource_class_old_api(self):
        """Try to update a node with resource class using older api version."""
        resource_class = data_utils.arbitrary_string()
        self.assertRaises(lib_exc.NotAcceptable,
                          self.client.update_node,
                          self.node['uuid'], resource_class=resource_class)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('95903480-f16d-4774-8775-6c7f87b27c59')
    def test_list_nodes_by_resource_class_old_api(self):
        """Try to list nodes with resource class using older api version."""
        resource_class = data_utils.arbitrary_string()
        self.assertRaises(
            lib_exc.NotAcceptable,
            self.client.list_nodes, resource_class=resource_class)
        self.assertRaises(
            lib_exc.NotAcceptable,
            self.client.list_nodes_detail, resource_class=resource_class)


class BaseNodesVifTest(base.BaseBaremetalTest):
    """Base class for tests attaching VIFs to a node."""

    min_microversion = '1.28'

    @classmethod
    def skip_checks(cls):
        super().skip_checks()
        if not CONF.service_available.neutron:
            raise cls.skipException('Neutron is not enabled.')

    def setUp(self):
        super().setUp()

        if CONF.network.shared_physical_network:
            if not CONF.compute.fixed_network_name:
                raise self.skipException(
                    'Unable to perform vif test as there is no network '
                    'defined for the [compute]fixed_network_name '
                    'parameter.')
            self.net = self.os_admin.networks_client.list_networks(
                name=CONF.compute.fixed_network_name)['networks'][0]
        else:
            self.net = self.os_admin.networks_client.\
                create_network()['network']
            self.addCleanup(self.os_admin.networks_client.delete_network,
                            self.net['id'])

        _, self.chassis = self.create_chassis()
        # The tests will mostly fail in this class if exposed to the
        # noop network interface, which is what the default is.
        _, self.node = self.create_node(self.chassis['uuid'],
                                        network_interface='flat')

        self.nport_id = self.create_vif()

    def create_vif(self, network_id=None):
        """Create a neutron port to attach to the node as a VIF.

        :param network_id: The network to create the port on. Defaults to
            the network set up for the test.
        """
        vif_id = self.os_admin.ports_client.create_port(
            network_id=network_id or self.net['id'])['port']['id']
        self.addCleanup(self.os_admin.ports_client.delete_port, vif_id)
        return vif_id


class TestNodesVif(BaseNodesVifTest):

    @decorators.idempotent_id('a3d319d0-cacb-4e55-a3dc-3fa8b74880f1')
    def test_vif_on_port(self):
        """Test attachment and detachment of VIFs on the node with port.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create port for the node.
        3) Attach VIF to the node.
        4) Check VIF info in VIFs list and port internal_info.
        5) Detach VIF from the node.
        6) Check that no more VIF info in VIFs list and port internal_info.
        """
        self.useFixture(
            api_microversion_fixture.APIMicroversionFixture('1.28'))
        _, self.port = self.create_port(self.node['uuid'],
                                        data_utils.rand_mac_address())
        self.client.vif_attach(self.node['uuid'], self.nport_id)
        _, body = self.client.vif_list(self.node['uuid'])
        self.assertEqual({'vifs': [{'id': self.nport_id}]}, body)
        _, port = self.client.show_port(self.port['uuid'])
        self.assertEqual(self.nport_id,
                         port['internal_info']['tenant_vif_port_id'])
        self.client.vif_detach(self.node['uuid'], self.nport_id)
        _, body = self.client.vif_list(self.node['uuid'])
        self.assertEqual({'vifs': []}, body)
        _, port = self.client.show_port(self.port['uuid'])
        self.assertNotIn('tenant_vif_port_id', port['internal_info'])

    @decorators.idempotent_id('95279515-7d0a-4f5f-987f-93e36aae5585')
    def test_vif_on_portgroup(self):
        """Test attachment and detachment of VIFs on the node with port group.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create port for the node.
        3) Create port group for the node.
        4) Plug port into port group.
        5) Attach VIF to the node.
        6) Check VIF info in VIFs list and port group internal_info, but
           not in port internal_info.
        7) Detach VIF from the node.
        8) Check that no VIF info in VIFs list and port group internal_info.
        """
        self.useFixture(
            api_microversion_fixture.APIMicroversionFixture('1.28'))
        _, self.port = self.create_port(self.node['uuid'],
                                        data_utils.rand_mac_address())
        _, self.portgroup = self.create_portgroup(
            self.node['uuid'], address=data_utils.rand_mac_address())

        patch = [{'path': '/portgroup_uuid',
                  'op': 'add',
                  'value': self.portgroup['uuid']}]
        self.client.update_port(self.port['uuid'], patch)

        self.client.vif_attach(self.node['uuid'], self.nport_id)
        _, body = self.client.vif_list(self.node['uuid'])
        self.assertEqual({'vifs': [{'id': self.nport_id}]}, body)

        _, port = self.client.show_port(self.port['uuid'])
        self.assertNotIn('tenant_vif_port_id', port['internal_info'])
        _, portgroup = self.client.show_portgroup(self.portgroup['uuid'])
        self.assertEqual(self.nport_id,
                         portgroup['internal_info']['tenant_vif_port_id'])

        self.client.vif_detach(self.node['uuid'], self.nport_id)
        _, body = self.client.vif_list(self.node['uuid'])
        self.assertEqual({'vifs': []}, body)
        _, portgroup = self.client.show_portgroup(self.portgroup['uuid'])
        self.assertNotIn('tenant_vif_port_id', portgroup['internal_info'])

    @decorators.idempotent_id('a3d319d0-cacb-4e55-a3dc-3fa8b74880f2')
    def test_vif_already_set(self):
        self.useFixture(
            api_microversion_fixture.APIMicroversionFixture('1.28'))
        _, self.port = self.create_port(self.node['uuid'],
                                        data_utils.rand_mac_address())
        self.client.vif_attach(self.node['uuid'], self.nport_id)
        _, body = self.client.vif_list(self.node['uuid'])
        self.assertEqual({'vifs': [{'id': self.nport_id}]}, body)

        self.assertRaises(lib_exc.Conflict, self.client.vif_attach,
                          self.node['uuid'], self.nport_id)

        self.client.vif_detach(self.node['uuid'], self.nport_id)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('628350f8-4498-4204-b546-f3c01b93c7e3')
    def test_vif_already_attached_on_internal_info(self):
        """Negative test for duplicated attachment/detachment of VIFs.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create port for the node.
        3) Attach VIF to the node.
        4) Try to attach the same VIF to the node.
        5) Detach VIF from the node.
        6) Try to detach the same VIF from the node.
        """
        self.useFixture(
            api_microversion_fixture.APIMicroversionFixture('1.28'))
        _, self.port = self.create_port(self.node['uuid'],
                                        data_utils.rand_mac_address())
        self.client.vif_attach(self.node['uuid'], self.nport_id)
        _, body = self.client.vif_list(self.node['uuid'])

        self.assertEqual({'vifs': [{'id': self.nport_id}]}, body)

        self.assertRaises(lib_exc.Conflict, self.client.vif_attach,
                          self.node['uuid'], self.nport_id)
        self.client.vif_detach(self.node['uuid'], self.nport_id)
        self.assertRaises(lib_exc.BadRequest, self.client.vif_detach,
                          self.node['uuid'], self.nport_id)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('ec0c14a4-6853-4907-9091-755c9c6c152f')
    def test_vif_already_attached_with_portgroups(self):
        """Negative test: try duplicated attachment of VIFs with port groups.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create port for the node.
        3) Create port group for the node.
        4) Plug port into port group.
        5) Attach VIF to the node.
        6) Try to attach the same VIF to the node.
        7) Check that VIF was not attached to port when portgroup is busy.
        8) Detach VIF from the node.
        9) Check there is no VIF data in port group internal info.
        """
        _, self.port = self.create_port(self.node['uuid'],
                                        data_utils.rand_mac_address())
        _, self.portgroup = self.create_portgroup(
            self.node['uuid'], address=data_utils.rand_mac_address())

        patch = [{'path': '/portgroup_uuid',
                  'op': 'add',
                  'value': self.portgroup['uuid']}]
        self.client.update_port(self.port['uuid'], patch)
        self.client.vif_attach(self.node['uuid'], self.nport_id)
        self.assertRaises(lib_exc.Conflict, self.client.vif_attach,
                          self.node['uuid'], self.nport_id)

        _, port = self.client.show_port(self.port['uuid'])
        self.assertNotIn('tenant_vif_port_id', port['internal_info'])

        self.client.vif_detach(self.node['uuid'], self.nport_id)
        _, portgroup = self.client.show_portgroup(self.portgroup['uuid'])
        self.assertNotIn('tenant_vif_port_id', portgroup['internal_info'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('91e08d6a-0438-4171-b404-bc86b0bc8861')
    def test_vif_attach_no_free_port(self):
        """Negative test for VIF attachment attempt with no free ports.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create port for the node.
        3) Attach VIF to the node.
        4) Try to attach new VIF to the same node with port.
        5) Check that VIF still attached with original port.
        """
        _, self.port = self.create_port(self.node['uuid'],
                                        data_utils.rand_mac_address())
        self.client.vif_attach(self.node['uuid'], self.nport_id)
        self.assertRaises(lib_exc.BadRequest, self.client.vif_attach,
                          self.node['uuid'], 'test-vif-new')
        _, port = self.client.show_port(self.port['uuid'])
        self.assertEqual(self.nport_id,
                         port['internal_info']['tenant_vif_port_id'])
        self.client.vif_detach(self.node['uuid'], self.nport_id)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('85b610cd-5ba8-49a7-8ce2-5e364056fd29')
    def test_vif_attach_no_port(self):
        """Negative test for VIF attachment attempt with no ports."""
        self.assertRaises(lib_exc.BadRequest,
                          self.client.vif_attach,
                          self.node['uuid'], self.nport_id)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('481777b8-8f0d-4932-af3c-1a8e166949f3')
    def test_vif_attach_with_empty_portgroup(self):
        """Negative test for VIF attachment attempt to empty port group.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create a port group for the node.
        3) Try to attach VIF to the node.
        4) Check that VIF info did not get to port group when there is no port.
        """
        _, self.portgroup = self.create_portgroup(
            self.node['uuid'], address=data_utils.rand_mac_address())
        self.assertRaises(lib_exc.BadRequest, self.client.vif_attach,
                          self.node['uuid'], self.nport_id)
        _, portgroup = self.client.show_portgroup(self.portgroup['uuid'])
        self.assertNotIn('tenant_vif_port_id', portgroup['internal_info'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('5572fecc-bc22-461a-a891-7f74e2e936bd')
    def test_vif_attach_port_not_in_portgroup(self):
        """Negative test for VIF attachment to the port not in port group.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create a port group for the node.
        3) Create a port for the node.
        4) Attach VIF to the node.
        5) Check that VIF was attached to the port.
        6) Check that VIF was NOT attached to the portgroup.
        """
        _, self.portgroup = self.create_portgroup(
            self.node['uuid'], address=data_utils.rand_mac_address())
        _, self.port = self.create_port(self.node['uuid'],
                                        data_utils.rand_mac_address())
        self.client.vif_attach(self.node['uuid'], self.nport_id)
        _, port = self.client.show_port(self.port['uuid'])
        self.assertEqual(self.nport_id,
                         port['internal_info']['tenant_vif_port_id'])
        _, portgroup = self.client.show_portgroup(self.portgroup['uuid'])
        self.assertNotIn('tenant_vif_port_id', portgroup['internal_info'])
        self.client.vif_detach(self.node['uuid'], self.nport_id)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('3affca81-9f3f-4dab-ad3d-77c892d8d0d7')
    def test_vif_attach_node_doesnt_exist(self):
        """Negative test to try to attach VIF to not-existing node."""
        self.assertRaises(lib_exc.NotFound,
                          self.client.vif_attach,
                          data_utils.rand_uuid(),
                          self.nport_id)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('da036225-47b0-43b7-9586-0d6390bd3cd9')
    def test_vif_detach_not_existing(self):
        """Negative test for VIF detachment of not existing VIF."""
        self.assertRaises(lib_exc.BadRequest,
                          self.client.vif_detach,
                          self.node['uuid'], self.nport_id)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('ff3c9ce2-4979-4a54-a860-fab088a6669f')
    def test_vif_detach_no_args(self):
        """Negative test for VIF detachment with lack of arguments."""
        self.assertRaises(lib_exc.BadRequest,
                          self.client.vif_detach,
                          self.node['uuid'], '')
        self.assertRaises(lib_exc.NotFound,
                          self.client.vif_detach,
                          '', '')
        self.assertRaises(lib_exc.NotFound,
                          self.client.vif_detach,
                          '', self.nport_id)


class TestNodesVifSelection(BaseNodesVifTest):
    """Tests of which port or port group a VIF is attached to.

    A node usually has more than one port or port group a VIF could be
    attached to. These tests cover how ironic chooses between them.
    """

    # NOTE: 1.67 allows the port or port group to be named in the request.
    min_microversion = '1.67'

    def _create_port(self, **kwargs):
        _, port = self.create_port(self.node['uuid'],
                                   data_utils.rand_mac_address(), **kwargs)
        return port

    def _create_portgroup(self):
        _, portgroup = self.create_portgroup(
            self.node['uuid'], address=data_utils.rand_mac_address())
        return portgroup

    def _detach(self, vif_id):
        try:
            self.client.vif_detach(self.node['uuid'], vif_id)
        except (lib_exc.BadRequest, lib_exc.NotFound):
            # Already detached, or never attached.
            pass

    def _attach(self, vif_id, **kwargs):
        self.client.vif_attach(self.node['uuid'], vif_id, **kwargs)
        self.addCleanup(self._detach, vif_id)

    def _network_with_physnet(self):
        """Find or create a network which is on a physical network.

        :returns: A tuple of the network and the name of its physical
            network.
        """
        physnet = self.net.get('provider:physical_network')
        if physnet:
            return self.net, physnet

        # The network of the test is not on a physical network, as is the
        # case for tunnelled project networks. Use existing networks only
        # to discover physnets, then create an isolated VLAN network.
        networks_client = self.os_admin.networks_client
        physnets = sorted(set(
            net['provider:physical_network']
            for net in networks_client.list_networks()['networks']
            if net.get('provider:physical_network')))
        if not physnets:
            raise self.skipException(
                'No physical network is available for a test network.')

        failures = []
        for physnet in physnets:
            try:
                net = networks_client.create_network(
                    name=data_utils.rand_name('vif-physnet'),
                    **{'provider:network_type': 'vlan',
                       'provider:physical_network': physnet})['network']
            except (lib_exc.BadRequest, lib_exc.Conflict,
                    lib_exc.ServiceUnavailable) as exc:
                # This physnet may lack a configured or available VLAN
                # range. Try the others, but report failure if none work.
                failures.append('%s: %s' % (physnet, exc))
                continue
            self.addCleanup(networks_client.delete_network, net['id'])
            return net, physnet

        self.fail('Could not create a VLAN test network on any physical '
                  'network. Attempts: %s' % '; '.join(failures))

    def _port_vif(self, port):
        _, port = self.client.show_port(port['uuid'])
        return port['internal_info'].get('tenant_vif_port_id')

    def _portgroup_vif(self, portgroup):
        _, portgroup = self.client.show_portgroup(portgroup['uuid'])
        return portgroup['internal_info'].get('tenant_vif_port_id')

    @decorators.idempotent_id('090c9730-7910-4035-b4cb-9a46de4e3390')
    def test_vif_attach_oldest_port(self):
        """Test that the port created first is used for equal ports.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create two ports for the node.
        3) Attach VIF to the node.
        4) Check that VIF was attached to the first port.
        """
        port1 = self._create_port()
        port2 = self._create_port()
        self._attach(self.nport_id)
        self.assertEqual(self.nport_id, self._port_vif(port1))
        self.assertIsNone(self._port_vif(port2))

    @decorators.idempotent_id('9b65d313-1a61-48d6-89f4-eba68045bbc1')
    def test_vif_attach_prefers_pxe_enabled_port(self):
        """Test that a port with PXE enabled is preferred.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create a port for the node and disable PXE on it.
        3) Create a second port for the node, with PXE enabled.
        4) Attach VIF to the node.
        5) Check that VIF was attached to the second port.
        """
        port1 = self._create_port(pxe_enabled=False)
        port2 = self._create_port()
        self._attach(self.nport_id)
        self.assertIsNone(self._port_vif(port1))
        self.assertEqual(self.nport_id, self._port_vif(port2))

    @decorators.idempotent_id('c4fdb461-5f84-457a-8cc9-c7e30c93d5d0')
    def test_vif_attach_prefers_port_on_physical_network(self):
        """Test that a port on the VIF's physical network is preferred.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create a port for the node without a physical network.
        3) Create a second port for the node, on the physical network of
           the VIF's network.
        4) Attach VIF to the node.
        5) Check that VIF was attached to the second port.
        """
        net, physnet = self._network_with_physnet()
        vif = self.create_vif(network_id=net['id'])
        port1 = self._create_port()
        port2 = self._create_port(physical_network=physnet)
        self._attach(vif)
        self.assertIsNone(self._port_vif(port1))
        self.assertEqual(vif, self._port_vif(port2))

    @decorators.idempotent_id('cb7a36aa-3e47-462a-aec0-1c3ed8d2bf2c')
    def test_vif_attach_prefers_portgroup(self):
        """Test that a port group is preferred to a port.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create a port for the node.
        3) Create a port group for the node, with a second port in it.
        4) Attach VIF to the node.
        5) Check that VIF was attached to the port group and to neither
           of the ports.
        """
        port1 = self._create_port()
        portgroup = self._create_portgroup()
        port2 = self._create_port(portgroup_uuid=portgroup['uuid'])
        self._attach(self.nport_id)
        self.assertEqual(self.nport_id, self._portgroup_vif(portgroup))
        self.assertIsNone(self._port_vif(port1))
        self.assertIsNone(self._port_vif(port2))

    @decorators.idempotent_id('2e077b20-f8d3-4d3a-8f2f-082bef430ffa')
    def test_vif_attach_physnet_preferred_over_portgroup(self):
        """A matching physical network takes precedence over a port group."""
        net, physnet = self._network_with_physnet()
        vif = self.create_vif(network_id=net['id'])
        portgroup = self._create_portgroup()
        # An unset physnet keeps the group eligible as a fallback, while
        # the standalone port has an explicit match.
        member = self._create_port(portgroup_uuid=portgroup['uuid'])
        port = self._create_port(physical_network=physnet)

        self._attach(vif)

        self.assertEqual(vif, self._port_vif(port))
        self.assertIsNone(self._portgroup_vif(portgroup))
        self.assertIsNone(self._port_vif(member))

    @decorators.idempotent_id('a291e1ca-36ec-4717-b4ef-b58a88439452')
    def test_vif_attach_matching_physnet_prefers_portgroup(self):
        """A port group wins when both candidates match the physnet."""
        net, physnet = self._network_with_physnet()
        vif = self.create_vif(network_id=net['id'])
        portgroup = self._create_portgroup()
        # Keep creation order identical to the physnet-over-portgroup test;
        # only the member's physnet changes, making the group a match too.
        member = self._create_port(portgroup_uuid=portgroup['uuid'],
                                   physical_network=physnet)
        port = self._create_port(physical_network=physnet)

        self._attach(vif)

        self.assertEqual(vif, self._portgroup_vif(portgroup))
        self.assertIsNone(self._port_vif(port))
        self.assertIsNone(self._port_vif(member))

    @decorators.idempotent_id('d7bcb7aa-e3d8-4869-bd90-5f36ea962099')
    def test_vif_attach_physnet_preferred_over_pxe(self):
        """A matching physical network takes precedence over PXE support."""
        net, physnet = self._network_with_physnet()
        vif = self.create_vif(network_id=net['id'])
        pxe_port = self._create_port()
        physnet_port = self._create_port(physical_network=physnet,
                                         pxe_enabled=False)

        self._attach(vif)

        self.assertEqual(vif, self._port_vif(physnet_port))
        self.assertIsNone(self._port_vif(pxe_port))

    @decorators.idempotent_id('b7107693-9275-4025-9a5b-55286eff0ef8')
    def test_vif_attach_multiple_vifs(self):
        """Test that each VIF is attached to a different port.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create two ports for the node.
        3) Attach two VIFs to the node.
        4) Check that each port has one of the VIFs, in order.
        5) Check that a third VIF cannot be attached.
        """
        port1 = self._create_port()
        port2 = self._create_port()
        vif2 = self.create_vif()
        vif3 = self.create_vif()
        self._attach(self.nport_id)
        self._attach(vif2)
        self.assertEqual(self.nport_id, self._port_vif(port1))
        self.assertEqual(vif2, self._port_vif(port2))
        _, body = self.client.vif_list(self.node['uuid'])
        self.assertCountEqual([{'id': self.nport_id}, {'id': vif2}],
                              body['vifs'])
        self.assertRaises(lib_exc.BadRequest, self.client.vif_attach,
                          self.node['uuid'], vif3)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('e500318b-6dc0-4d37-a777-47af5a569d33')
    def test_vif_attach_ports_of_attached_portgroup_not_free(self):
        """Negative test: the ports of an attached port group are in use.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create a port group for the node, with two ports in it.
        3) Attach VIF to the node.
        4) Check that VIF was attached to the port group.
        5) Check that a second VIF cannot be attached, and that it was
           not attached to either port of the port group.
        """
        portgroup = self._create_portgroup()
        port1 = self._create_port(portgroup_uuid=portgroup['uuid'])
        port2 = self._create_port(portgroup_uuid=portgroup['uuid'])
        vif2 = self.create_vif()
        self._attach(self.nport_id)
        self.assertEqual(self.nport_id, self._portgroup_vif(portgroup))
        self.assertRaises(lib_exc.BadRequest, self.client.vif_attach,
                          self.node['uuid'], vif2)
        self.assertIsNone(self._port_vif(port1))
        self.assertIsNone(self._port_vif(port2))

    @decorators.idempotent_id('944a49cb-9f98-4313-8d97-1142614c1f0b')
    def test_vif_attach_port_uuid(self):
        """Test attaching a VIF to the port named in the request.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create two ports for the node.
        3) Attach VIF to the node, naming the second port.
        4) Check that VIF was attached to the second port.
        """
        port1 = self._create_port()
        port2 = self._create_port()
        self._attach(self.nport_id, port_uuid=port2['uuid'])
        self.assertIsNone(self._port_vif(port1))
        self.assertEqual(self.nport_id, self._port_vif(port2))

    @decorators.idempotent_id('95d15f9e-e5af-43f3-8c45-45acf0733af8')
    def test_vif_attach_portgroup_uuid(self):
        """Test attaching a VIF to the port group named in the request.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create two port groups for the node, each with a port in it.
        3) Attach VIF to the node, naming the second port group.
        4) Check that VIF was attached to the second port group.
        """
        portgroup1 = self._create_portgroup()
        self._create_port(portgroup_uuid=portgroup1['uuid'])
        portgroup2 = self._create_portgroup()
        self._create_port(portgroup_uuid=portgroup2['uuid'])
        self._attach(self.nport_id, portgroup_uuid=portgroup2['uuid'])
        self.assertIsNone(self._portgroup_vif(portgroup1))
        self.assertEqual(self.nport_id, self._portgroup_vif(portgroup2))

    @decorators.attr(type='negative')
    @decorators.idempotent_id('806da580-945a-446d-80fb-0f8102b5c5c0')
    def test_vif_attach_port_uuid_not_free(self):
        """Negative test: the port named in the request is in use.

        Test steps:
        1) Create chassis and node in setUp.
        2) Create two ports for the node.
        3) Attach VIF to the node, which uses the first port.
        4) Check that a second VIF naming the first port cannot be
           attached, and that it was not attached to the second port.
        """
        port1 = self._create_port()
        port2 = self._create_port()
        vif2 = self.create_vif()
        self._attach(self.nport_id)
        self.assertEqual(self.nport_id, self._port_vif(port1))
        self.assertRaises(lib_exc.BadRequest, self.client.vif_attach,
                          self.node['uuid'], vif2, port_uuid=port1['uuid'])
        self.assertIsNone(self._port_vif(port2))


class TestHardwareInterfaces(base.BaseBaremetalTest):

    min_microversion = '1.31'
    # Subclasses can override this with more interfaces available in later API
    # versions.
    hardware_interfaces = [
        'boot',
        'console',
        'deploy',
        'inspect',
        'management',
        'power',
        'raid',
        'vendor',
    ]

    @classmethod
    def skip_checks(cls):
        super(TestHardwareInterfaces, cls).skip_checks()
        if CONF.baremetal.driver != 'fake-hardware':
            raise cls.skipException('These tests rely on fake-hardware')

    @property
    def optional_interfaces(self):
        return set(self.hardware_interfaces) - {'boot', 'deploy',
                                                'management', 'power'}

    def setUp(self):
        super(TestHardwareInterfaces, self).setUp()

        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(self.chassis['uuid'])

        # Reset optional interfaces to non-default values
        for iface in self.optional_interfaces:
            self.client.update_node(self.node['uuid'],
                                    [{'path': '/%s_interface' % iface,
                                      'op': 'add',
                                      'value': 'no-%s' % iface}])

    @decorators.idempotent_id('be4f7bcf-d9ce-48a4-b2ae-88202bdc730b')
    def test_set_interfaces(self):
        for iface in self.hardware_interfaces:
            field = '%s_interface' % iface
            self.client.update_node(self.node['uuid'],
                                    [{'path': '/%s' % field,
                                      'op': 'add',
                                      'value': 'fake'}])
            _, node = self.client.show_node(self.node['uuid'])
            self.assertEqual('fake', node[field])

    @decorators.idempotent_id('8c01be8a-3608-43b9-b4c8-f27e7100e09a')
    def test_reset_interfaces(self):
        for iface in self.hardware_interfaces:
            field = '%s_interface' % iface
            self.client.update_node(self.node['uuid'],
                                    [{'path': '/%s' % field,
                                      'op': 'remove'}])
            _, node = self.client.show_node(self.node['uuid'])
            if (iface in ['boot', 'deploy', 'inspect', 'network']
                    and 'fake' != node[field]):
                # NOTE(TheJulia): Depending on the remote configuration
                # these interfaces may have explicit defaults which the
                # reset action changes the value to. This is okay, but
                # we need to not fail when that is the case.
                self.assertNotEqual(self.node[field], node[field])
            else:
                # NOTE(abongale): Use startswith instead of exact equality to
                # handle cases where the interface value may have a prefix
                # (e.g., graphical console interface returns 'fake-graphical')
                self.assertTrue(node[field].startswith('fake'))


class TestResetInterfaces(TestHardwareInterfaces):

    min_microversion = '1.45'

    @classmethod
    def skip_checks(cls):
        super(TestResetInterfaces, cls).skip_checks()
        if 'ipmi' not in CONF.baremetal.enabled_hardware_types:
            raise cls.skipException('These tests rely on ipmi enabled')

    @decorators.idempotent_id('9cf13398-c689-429a-8f62-bd37a35b6721')
    def test_no_reset_by_default(self):
        self.assertRaises(
            lib_exc.BadRequest,
            self.client.update_node,
            self.node['uuid'],
            [{'path': '/driver', 'value': 'ipmi', 'op': 'replace'}])
        _, node = self.client.show_node(self.node['uuid'])
        self.assertEqual('fake-hardware', node['driver'])

    @decorators.idempotent_id('5f33163c-6fe8-42c3-abef-8bfdc766e2cb')
    def test_reset_all_interfaces(self):
        self.client.update_node(self.node['uuid'],
                                [{'path': '/driver',
                                  'value': 'ipmi',
                                  'op': 'replace'}],
                                reset_interfaces=True)
        _, node = self.client.show_node(self.node['uuid'])
        for iface in self.hardware_interfaces:
            self.assertNotEqual('fake', node['%s_interface' % iface])


class TestNodesTraits(base.BaseBaremetalTest):

    min_microversion = '1.37'

    def setUp(self):
        super(TestNodesTraits, self).setUp()
        self.useFixture(
            api_microversion_fixture.APIMicroversionFixture(
                TestNodesTraits.min_microversion)
        )
        _, self.chassis = self.create_chassis()
        # One standard trait & one custom trait.
        self.traits = ['CUSTOM_TRAIT1', 'HW_CPU_X86_VMX']
        _, self.node = self.create_node(self.chassis['uuid'])

    @decorators.idempotent_id('5c3a2dd0-af10-474d-a209-d30426e1eb5d')
    def test_list_node_traits(self):
        """List traits for a node."""
        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual([], body['traits'])

        self.client.set_node_traits(self.node['uuid'], self.traits)
        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual(self.traits, sorted(body['traits']))

    @decorators.attr(type='negative')
    @decorators.idempotent_id('3b83dbd3-4a89-4173-920a-ca33ed3aad69')
    def test_list_node_traits_non_existent_node(self):
        """Try to list traits for a non-existent node."""
        node_uuid = uuidutils.generate_uuid()
        self.assertRaises(
            lib_exc.NotFound,
            self.client.list_node_traits, node_uuid)

    @decorators.idempotent_id('aa961bf6-ea2f-484b-961b-eae2da0e6b7e')
    def test_set_node_traits(self):
        """Set the traits for a node."""
        self.client.set_node_traits(self.node['uuid'], self.traits)

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual(self.traits, sorted(body['traits']))

        self.client.set_node_traits(self.node['uuid'], [])

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual([], body['traits'])

    @decorators.idempotent_id('727a5e11-5654-459f-8af6-e14eb987a283')
    def test_set_node_traits_max_traits(self):
        """Set the maximum number of traits for a node."""
        traits = ['CUSTOM_TRAIT%d' % i for i in range(50)]
        self.client.set_node_traits(self.node['uuid'], traits)

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual(sorted(traits), sorted(body['traits']))

    @decorators.attr(type='negative')
    @decorators.idempotent_id('75831f5d-ca44-403b-8fd6-f7cad95b1c54')
    def test_set_node_traits_too_many(self):
        """Set more than the maximum number of traits for a node."""
        traits = ['CUSTOM_TRAIT%d' % i for i in range(51)]
        self.assertRaises(
            lib_exc.BadRequest,
            self.client.set_node_traits, self.node['uuid'], traits)

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual([], body['traits'])

    @decorators.idempotent_id('d81ceeab-a50f-427a-bc5a-aa916478d0d3')
    def test_set_node_traits_duplicate_trait(self):
        """Set the traits for a node, ensuring duplicates are ignored."""
        self.client.set_node_traits(self.node['uuid'],
                                    ['CUSTOM_TRAIT1', 'CUSTOM_TRAIT1'])

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual(['CUSTOM_TRAIT1'], body['traits'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('2fb4c9d9-8e5b-4189-b547-26596014491c')
    def test_set_node_traits_non_existent_node(self):
        """Try to set traits for a non-existent node."""
        node_uuid = uuidutils.generate_uuid()
        self.assertRaises(
            lib_exc.NotFound,
            self.client.set_node_traits, node_uuid, ['CUSTOM_TRAIT1'])

    @decorators.idempotent_id('47db09d9-af2b-424d-9d51-7efca2920f20')
    def test_add_node_trait_long(self):
        """Add a node trait of the largest possible length."""
        trait_long_name = 'CUSTOM_' + data_utils.arbitrary_string(248).upper()
        self.client.add_node_trait(self.node['uuid'], trait_long_name)

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual([trait_long_name], body['traits'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('2a4daa8d-2b85-40ac-a8a0-0462cc9a57ef')
    def test_add_node_trait_too_long(self):
        """Try to add a node trait longer than the largest possible length."""
        trait_long_name = 'CUSTOM_' + data_utils.arbitrary_string(249).upper()
        self.assertRaises(
            lib_exc.BadRequest,
            self.client.add_node_trait, self.node['uuid'], trait_long_name)

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual([], body['traits'])

    @decorators.idempotent_id('4b737e7f-101e-493e-b5ce-494fbffe18fd')
    def test_add_node_trait_duplicate_trait(self):
        """Add a node trait that already exists."""
        self.client.add_node_trait(self.node['uuid'], 'CUSTOM_TRAIT1')
        self.client.add_node_trait(self.node['uuid'], 'CUSTOM_TRAIT1')

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual(['CUSTOM_TRAIT1'], body['traits'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('65bce181-89ce-435e-a7d8-3ba60aafd08d')
    def test_add_node_trait_too_many(self):
        """Add a trait to a node that would exceed the maximum."""
        traits = ['CUSTOM_TRAIT%d' % i for i in range(50)]
        self.client.set_node_traits(self.node['uuid'], traits)

        self.assertRaises(
            lib_exc.BadRequest,
            self.client.add_node_trait, self.node['uuid'], 'CUSTOM_TRAIT50')

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual(sorted(traits), sorted(body['traits']))

    @decorators.attr(type='negative')
    @decorators.idempotent_id('cca0e831-32af-4ce9-bfce-d3834fea57aa')
    def test_add_node_trait_non_existent_node(self):
        """Try to add a trait to a non-existent node."""
        node_uuid = uuidutils.generate_uuid()
        self.assertRaises(
            lib_exc.NotFound,
            self.client.add_node_trait, node_uuid, 'CUSTOM_TRAIT1')

    @decorators.idempotent_id('e4bf8bf0-3004-44bc-8bfe-f9f1a167d999')
    def test_remove_node_traits(self):
        """Remove all traits from a node."""
        self.client.set_node_traits(self.node['uuid'], self.traits)

        self.client.remove_node_traits(self.node['uuid'])

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual([], body['traits'])

    @decorators.idempotent_id('4d8c9a35-0036-4139-85c1-5f242395680f')
    def test_remove_node_traits_no_traits(self):
        """Remove all traits from a node that has no traits."""
        self.client.remove_node_traits(self.node['uuid'])

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual([], body['traits'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('625c911a-48e8-4bef-810b-7cf33c0846a2')
    def test_remove_node_traits_non_existent_node(self):
        """Try to remove all traits from a non-existent node."""
        node_uuid = uuidutils.generate_uuid()
        self.assertRaises(
            lib_exc.NotFound,
            self.client.remove_node_traits, node_uuid)

    @decorators.idempotent_id('3591d514-39b9-425e-9afe-ea74ae347486')
    def test_remove_node_trait(self):
        """Remove a trait from a node."""
        self.client.set_node_traits(self.node['uuid'], self.traits)

        self.client.remove_node_trait(self.node['uuid'], 'CUSTOM_TRAIT1')

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual(['HW_CPU_X86_VMX'], body['traits'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('b50ae543-5e5e-4b1a-b2f2-9e00fe55974b')
    def test_remove_node_trait_non_existent_trait(self):
        """Try to remove a non-existent trait from a node."""
        self.assertRaises(
            lib_exc.NotFound,
            self.client.remove_node_trait, self.node['uuid'], 'CUSTOM_TRAIT1')

    @decorators.attr(type='negative')
    @decorators.idempotent_id('f1469745-7cdf-4cae-9699-73d029c47bc3')
    def test_remove_node_trait_non_existent_node(self):
        """Try to remove a trait from a non-existent node."""
        node_uuid = uuidutils.generate_uuid()
        self.assertRaises(
            lib_exc.NotFound,
            self.client.remove_node_trait, node_uuid, 'CUSTOM_TRAIT1')

    @decorators.idempotent_id('03f9e57f-e584-448a-926f-53035e583e7e')
    def test_list_nodes_detail(self):
        """Get detailed nodes list."""
        self.client.set_node_traits(self.node['uuid'], self.traits)

        _, body = self.client.list_nodes_detail()
        self.assertGreaterEqual(len(body['nodes']), 1)

        for node in body['nodes']:
            self.assertIn('traits', node)
            if node['uuid'] == self.node['uuid']:
                self.assertEqual(self.traits, sorted(node['traits']))

    @decorators.idempotent_id('2b82f704-1580-403a-af92-92c29a7eebb7')
    def test_list_nodes_traits_field(self):
        """Get nodes list with the traits field."""
        self.client.set_node_traits(self.node['uuid'], self.traits)

        _, body = self.client.list_nodes(fields='uuid,traits')
        self.assertGreaterEqual(len(body['nodes']), 1)

        for node in body['nodes']:
            self.assertIn('traits', node)
            if node['uuid'] == self.node['uuid']:
                self.assertEqual(self.traits, sorted(node['traits']))

    @decorators.idempotent_id('c83c537a-76aa-4d8a-8673-128d01ee403d')
    def test_show_node(self):
        """Show a node with traits."""
        self.client.set_node_traits(self.node['uuid'], self.traits)

        _, body = self.client.show_node(self.node['uuid'])

        self.assertIn('traits', body)
        self.assertEqual(self.traits, sorted(body['traits']))

    @decorators.attr(type='negative')
    @decorators.idempotent_id('9ab6a19c-83b9-4600-b55b-325a51e2f8f6')
    def test_update_node_traits(self):
        """Try updating an existing node with traits."""
        patch = [{'path': '/traits',
                  'op': 'add',
                  'value': ['CUSTOM_TRAIT1']}]
        self.assertRaises(
            lib_exc.BadRequest,
            self.client.update_node, self.node['uuid'], patch)

        _, body = self.client.list_node_traits(self.node['uuid'])
        self.assertEqual([], body['traits'])


class TestNodesTraitsOldApi(base.BaseBaremetalTest):

    def setUp(self):
        super(TestNodesTraitsOldApi, self).setUp()
        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(self.chassis['uuid'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('5419af7b-4e27-4be4-88f6-e01c598a8102')
    def test_list_node_traits_old_api(self):
        """Try to list traits for a node using an older api version."""
        self.assertRaises(
            lib_exc.NotAcceptable,
            self.client.list_node_traits, self.node['uuid'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('a4353f3a-bedc-4579-9c7e-4bebcd95903d')
    def test_add_node_trait_old_api(self):
        """Try to add a trait to a node using an older api version."""
        exc = self.assertRaises(
            lib_exc.UnexpectedResponseCode,
            self.client.add_node_trait, self.node['uuid'], 'CUSTOM_TRAIT1')
        self.assertEqual(405, exc.resp.status)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('91cc43d8-2f6f-4b1b-95e9-68dedca54e6b')
    def test_set_node_traits_old_api(self):
        """Try to set traits for a node using an older api version."""
        exc = self.assertRaises(
            lib_exc.UnexpectedResponseCode,
            self.client.set_node_traits, self.node['uuid'], ['CUSTOM_TRAIT1'])
        self.assertEqual(405, exc.resp.status)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('0f9af890-a57a-4c25-86c8-6418d1b8f4d4')
    def test_remove_node_trait_old_api(self):
        """Try to remove a trait from a node using an older api version."""
        self.assertRaises(
            lib_exc.NotFound,
            self.client.remove_node_trait, self.node['uuid'], 'CUSTOM_TRAIT1')

    @decorators.attr(type='negative')
    @decorators.idempotent_id('f8375b3c-1939-4d1c-97c4-d23e10680090')
    def test_remove_node_traits_old_api(self):
        """Try to remove all traits from a node using an older api version."""
        self.assertRaises(
            lib_exc.NotFound,
            self.client.remove_node_traits, self.node['uuid'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('525eeb59-b7ce-413d-a37b-401e67402a4c')
    def test_list_nodes_detail_old_api(self):
        """Get detailed nodes list, ensure they have no traits."""
        _, body = self.client.list_nodes_detail()
        self.assertGreaterEqual(len(body['nodes']), 1)

        for node in body['nodes']:
            self.assertNotIn('traits', node)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('eb75b3c8-ac9c-4399-90a2-c0030bfde7a6')
    def test_list_nodes_traits_field(self):
        """Try to list nodes' traits field using older api version."""
        self.assertRaises(
            lib_exc.NotAcceptable,
            self.client.list_nodes, fields='traits')

    @decorators.attr(type='negative')
    @decorators.idempotent_id('214ae7fc-149b-4657-b6bc-66353d49ade8')
    def test_show_node_old_api(self):
        """Show a node, ensure it has no traits."""
        _, body = self.client.show_node(self.node['uuid'])
        self.assertNotIn('traits', body)


class TestNodeFault(base.BaseBaremetalTest):
    """Tests for fault of baremetal nodes."""

    min_microversion = '1.42'

    def setUp(self):
        super(TestNodeFault, self).setUp()

        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(self.chassis['uuid'])

    @decorators.idempotent_id('649b4660-4f76-4d67-94df-6631a2cb2cd9')
    def test_fault_shown(self):
        _, loaded_node = self.client.show_node(self.node['uuid'])
        self.assertIn('fault', loaded_node)

    @decorators.idempotent_id('62f453be-8f30-4cfe-a19a-23656068e546')
    def test_list_nodes_fault(self):
        _, body = self.client.list_nodes()
        self.assertIn(self.node['uuid'], [n['uuid'] for n in body['nodes']])

        _, body = self.client.list_nodes(fault='power failure')
        self.assertNotIn(self.node['uuid'],
                         [n['uuid'] for n in body['nodes']])

    @decorators.idempotent_id('c8fb55f1-873f-4fb9-bd57-6f1de0479873')
    def test_list_nodes_with_invalid_fault(self):
        self.assertRaises(
            lib_exc.BadRequest,
            self.client.list_nodes, fault='somefake')


class TestNodeProtected(base.BaseBaremetalTest):
    """Tests for protected baremetal nodes."""

    min_microversion = '1.48'

    def setUp(self):
        super(TestNodeProtected, self).setUp()

        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(
            self.chassis['uuid'],
            # Fake deploy interface to bypass cleaning in the test flow.
            deploy_interface='fake',
            # Noop network interface to skip networking involvement.
            network_interface='noop')
        self.provide_node(self.node['uuid'])

    @decorators.idempotent_id('52f0cb1c-ad7b-43dc-8e22-a76438b67716')
    def test_node_protected_set_unset(self):
        self.deploy_node(self.node['uuid'])
        _, self.node = self.client.show_node(self.node['uuid'])
        self.assertFalse(self.node['protected'])
        self.assertIsNone(self.node['protected_reason'])

        self.client.update_node(self.node['uuid'], protected=True,
                                protected_reason='reason!')
        _, self.node = self.client.show_node(self.node['uuid'])
        self.assertTrue(self.node['protected'])
        self.assertEqual('reason!', self.node['protected_reason'])

        self.client.update_node(self.node['uuid'], protected=False)
        _, self.node = self.client.show_node(self.node['uuid'])
        self.assertFalse(self.node['protected'])
        self.assertIsNone(self.node['protected_reason'])

    @decorators.idempotent_id('8fbd101e-90e6-4843-b41a-556b34802972')
    def test_node_protected(self):
        self.deploy_node(self.node['uuid'])
        self.client.update_node(self.node['uuid'], protected=True)

        self.assertRaises(lib_exc.Forbidden,
                          self.set_node_provision_state,
                          self.node['uuid'], 'deleted', 'available')
        self.assertRaises(lib_exc.Forbidden,
                          self.set_node_provision_state,
                          self.node['uuid'], 'rebuild', 'active')
        self.client.update_node(self.node['uuid'], protected=False)

    @decorators.idempotent_id('04a21b51-2991-4213-8c2f-a96cfdada802')
    def test_node_protected_from_deletion(self):
        self.deploy_node(self.node['uuid'])
        self.client.update_node(self.node['uuid'], protected=True,
                                maintenance=True)
        # undo maintenance because we can't teardown something
        # in maintenance.
        self.addCleanup(self.client.update_node, self.node['uuid'],
                        maintenance=False)
        self.assertRaises(lib_exc.Forbidden,
                          self.client.delete_node,
                          self.node['uuid'])
        self.client.update_node(self.node['uuid'], protected=False)

    @decorators.attr(type='negative')
    @decorators.idempotent_id('1c819f4c-6c1d-4150-ba4a-3b0dcb3c8694')
    def test_node_protected_negative(self):
        # Cannot be set for available nodes
        self.assertRaises(lib_exc.Conflict,
                          self.client.update_node,
                          self.node['uuid'], protected=True)

        self.deploy_node(self.node['uuid'])

        # Reason cannot be set for nodes that are not protected
        self.assertRaises(lib_exc.BadRequest,
                          self.client.update_node,
                          self.node['uuid'], protected_reason='reason!')
        self.client.update_node(self.node['uuid'], protected=False)


class TestNodesProtectedOldApi(base.BaseBaremetalTest):

    def setUp(self):
        super(TestNodesProtectedOldApi, self).setUp()
        _, self.chassis = self.create_chassis()

        _, self.node = self.create_node(self.chassis['uuid'])
        self.useFixture(
            api_microversion_fixture.APIMicroversionFixture('1.31'))
        # Now with a 1.31 microversion, swap the deploy and network
        # interfaces into place so the test doesn't break depending on
        # the environment's default state.
        self.client.update_node(self.node['uuid'],
                                [{'path': '/deploy_interface',
                                  'op': 'replace',
                                  'value': 'fake'},
                                 {'path': '/network_interface',
                                  'op': 'replace',
                                  'value': 'noop'}])
        self.useFixture(api_microversion_fixture.APIMicroversionFixture('1.1'))
        self.deploy_node(self.node['uuid'])
        _, self.node = self.client.show_node(self.node['uuid'])

    @decorators.attr(type='negative')
    @decorators.idempotent_id('08971546-27cc-40ab-851e-ba7bb52c00ab')
    def test_node_protected_old_api(self):
        exc = self.assertRaises(
            lib_exc.RestClientException,
            self.client.update_node, self.node['uuid'], protected=True)
        # 400 for old ironic, 406 for new ironic with old microversion.
        self.assertIn(exc.resp.status, (400, 406))


class TestNodeConductor(base.BaseBaremetalTest):
    """Tests for conductor field of baremetal nodes."""

    min_microversion = '1.49'

    def setUp(self):
        super(TestNodeConductor, self).setUp()

        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(self.chassis['uuid'])

    @decorators.idempotent_id('1af888b2-2a19-43da-8181-a5381d6ff536')
    def test_conductor_exposed(self):
        _, loaded_node = self.client.show_node(self.node['uuid'])
        self.assertIn('conductor', loaded_node)

    @decorators.idempotent_id('53bcef99-2989-4755-aa8f-c31037cd15de')
    def test_list_nodes_by_conductor(self):
        _, loaded_node = self.client.show_node(self.node['uuid'])
        hostname = loaded_node['conductor']

        _, nodes = self.client.list_nodes(conductor=hostname)
        self.assertIn(self.node['uuid'],
                      [n['uuid'] for n in nodes['nodes']])


class TestNodeDescription(base.BaseBaremetalTest):
    """Tests for the description field."""

    min_microversion = '1.51'

    def setUp(self):
        super(TestNodeDescription, self).setUp()

        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(self.chassis['uuid'])

    @decorators.idempotent_id('66d0da49-e5ac-4f49-b065-9d2207d8a3af')
    def test_description_exposed(self):
        _, loaded_node = self.client.show_node(self.node['uuid'])
        self.assertIn('description', loaded_node)

    @decorators.idempotent_id('85b4a4b5-37e5-4b60-8dc7-f5a26dfa78a3')
    def test_node_description_set_unset(self):
        self.client.update_node(self.node['uuid'], description='meow')
        _, self.node = self.client.show_node(self.node['uuid'])
        self.assertEqual('meow', self.node['description'])

        self.client.update_node(self.node['uuid'], description=None)
        _, self.node = self.client.show_node(self.node['uuid'])
        self.assertIsNone(self.node['description'])

    @decorators.idempotent_id('3d649bb3-a58b-4b9e-8dfa-41ab634b1153')
    def test_create_node_with_description(self):
        _, body = self.create_node(self.chassis['uuid'], description='meow')
        self.assertEqual('meow', body['description'])


class TestNodeGraphicalConsole(base.BaseBaremetalTest,
                               compute.NoVNCValidateMixin):
    """Tests for fake-graphical console connection."""

    min_microversion = '1.96'

    @classmethod
    def skip_checks(cls):
        super(TestNodeGraphicalConsole, cls).skip_checks()
        if CONF.baremetal.driver != 'fake-hardware':
            raise cls.skipException('These tests rely on fake-hardware')
        if 'fake-graphical' not in CONF.baremetal.enabled_console_interfaces:
            raise cls.skipException('These tests rely on fake-graphical being'
                                    'included in enabled_console_interfaces')

    def setUp(self):
        super(TestNodeGraphicalConsole, self).setUp()

        _, self.chassis = self.create_chassis()
        _, self.node = self.create_node(self.chassis['uuid'],
                                        console_interface="fake-graphical")

    @decorators.idempotent_id('73964fbf-5206-4bf3-96ba-aa8630506710')
    def test_graphical_console_connection(self):
        self.client.set_console_mode(self.node['uuid'], True)
        waiters.wait_for_bm_node_status(self.client, self.node['uuid'],
                                        'console_enabled', True)
        self.addCleanup(self.client.set_console_mode, self.node['uuid'],
                        False)

        _, body = self.client.get_console(self.node['uuid'])
        console_info = body['console_info']
        self.assertEqual('vnc', console_info['type'])
        # Do the initial HTTP Request to novncproxy to get the NoVNC JavaScript
        self.validate_novnc_html(console_info['url'])
        # Do the WebSockify HTTP Request to novncproxy to do the RFB connection
        self.websocket = compute.create_websocket(console_info['url'])
        self.addCleanup(self.websocket.close)
        # Validate that we successfully connected and upgraded to Web Sockets
        self.validate_websocket_upgrade()
        # Validate the RFB Negotiation to determine if a valid VNC session
        self.validate_rfb_negotiation()
